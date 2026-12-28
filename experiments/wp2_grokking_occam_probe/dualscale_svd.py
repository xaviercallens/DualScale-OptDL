"""O(r^3) Dual-Scale SVD spectral homotopy filter and Conway-Sloane E8-EF21 lattice quantizer.

Clean-room MIT implementation matching `docs/IMPLEMENTATION_PLAN.md` §4.2.2:
  1. Reduced QR on low-rank adapter factors `B (d_out x r)` and `A^T (d_in x r)` followed by
     an `r x r` SVD (`O(r^3)`), never forming `d_out x d_in` inside the SVD decomposition.
  2. Dual-Scale Gaussian spectral homotopy filter `s̃_k(σ) = s_k * exp(-σ^2 * (k / r)^2)`
     with UV floor `σ >= σ_min > 0` (and exact identity negative control at `σ = 0`).
  3. Exact Conway-Sloane `E_8 = D_8 ∪ (D_8 + 1/2)` nearest-lattice-point quantizer in `R^8`
     paired with shared random orthogonal rotation (`QR` Haar-like) and `EF21` error feedback.
"""

from __future__ import annotations

import numpy as np


def dualscale_filter_lora(
    b_mat: np.ndarray,
    a_mat: np.ndarray,
    sigma: float,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Filter low-rank adapter `DeltaW = B @ A` via O(r^3) reduced QR + r x r SVD.

    Returns `(B_filtered, A_filtered, filtered_singular_values)`.
    """
    if b_mat.ndim != 2 or a_mat.ndim != 2 or b_mat.shape[1] != a_mat.shape[0]:
        raise ValueError("Incompatible LoRA shapes for B (d_out, r) and A (r, d_in)")
    rank = b_mat.shape[1]
    if sigma < 0.0:
        raise ValueError("Dual-Scale homotopy scale sigma must be non-negative")

    qb, rb = np.linalg.qr(b_mat, mode="reduced")        # (d_out, r), (r, r)
    qa, ra = np.linalg.qr(a_mat.T, mode="reduced")      # (d_in, r),  (r, r)
    core = rb @ ra.T                                     # (r, r) — tiny O(r^3) SVD!
    u_core, sing, vt_core = np.linalg.svd(core, full_matrices=False)

    idx = np.arange(rank, dtype=np.float64)
    weights = np.exp(-(sigma * sigma) * ((idx / max(rank, 1)) ** 2))
    sing_filtered = sing * weights
    sqrt_s = np.sqrt(np.maximum(sing_filtered, 0.0))

    b_new = (qb @ u_core) * sqrt_s[None, :]
    a_new = (sqrt_s[:, None]) * (vt_core @ qa.T)
    return b_new, a_new, sing_filtered


def dualscale_sigma_schedule(
    step: int,
    total_steps: int,
    sigma_max: float = 2.2,
    sigma_min: float = 0.25,
) -> float:
    """Geometric IR -> UV Dual-Scale homotopy schedule clamped above self-dual floor `sigma_min`."""
    if total_steps <= 1:
        return sigma_min
    progress = min(max(step / float(total_steps - 1), 0.0), 1.0)
    return float(sigma_min + (sigma_max - sigma_min) * ((1.0 - progress) ** 1.5))


def _nearest_d8(x: np.ndarray) -> np.ndarray:
    """Exact Conway-Sloane nearest point in `D_8 = {z in Z^8 : sum(z) is even}`.

    Vectorized over input `x` of shape `(..., 8)`.
    """
    rounded = np.rint(x)
    parity = np.mod(np.sum(rounded, axis=-1), 2.0)
    odd_mask = parity != 0.0
    if np.any(odd_mask):
        # Flip the coordinate with the largest rounding residual |x_i - round(x_i)|
        diff = x - rounded
        worst_idx = np.argmax(np.abs(diff), axis=-1)
        step = np.where(np.take_along_axis(diff, worst_idx[..., None], axis=-1)[..., 0] >= 0.0, 1.0, -1.0)
        flat_r = rounded.reshape(-1, 8)
        flat_m = odd_mask.reshape(-1)
        flat_w = worst_idx.reshape(-1)
        flat_s = step.reshape(-1)
        rows = np.nonzero(flat_m)[0]
        flat_r[rows, flat_w[rows]] += flat_s[rows]
        rounded = flat_r.reshape(x.shape)
    return rounded


def quantize_e8(x: np.ndarray, scale: float = 1.0) -> np.ndarray:
    """Exact nearest-lattice-point quantizer on `scale * E_8` (`E_8 = D_8 ∪ (D_8 + 1/2)`).

    Note: `covolume(E_8) = 1`, matching `Z^8` (`covolume(Z^8) = 1`) at equal lattice density!
    """
    if scale <= 0.0:
        raise ValueError("Lattice scale must be strictly positive")
    orig_shape = x.shape
    flat = x.reshape(-1)
    pad = (8 - (flat.size % 8)) % 8
    if pad:
        flat = np.concatenate([flat, np.zeros(pad, dtype=np.float64)])
    blocks = (flat / scale).reshape(-1, 8)

    cand_d8 = _nearest_d8(blocks)
    cand_coset = _nearest_d8(blocks - 0.5) + 0.5

    dist_d8 = np.sum((blocks - cand_d8) ** 2, axis=-1)
    dist_coset = np.sum((blocks - cand_coset) ** 2, axis=-1)
    best = np.where((dist_coset < dist_d8)[:, None], cand_coset, cand_d8) * scale
    out = best.reshape(-1)
    if pad:
        out = out[:-pad]
    return out.reshape(orig_shape)


def quantize_z8(x: np.ndarray, scale: float = 1.0) -> np.ndarray:
    """Matched unit-covolume cubic integer lattice `scale * Z^8` baseline."""
    if scale <= 0.0:
        raise ValueError("Lattice scale must be strictly positive")
    return np.rint(x / scale) * scale


def random_orthogonal_8d(seed: int) -> np.ndarray:
    """Deterministic Haar-distributed 8x8 orthogonal matrix via QR with positive R diagonal."""
    rng = np.random.default_rng(seed)
    g = rng.standard_normal((8, 8))
    q, r = np.linalg.qr(g)
    signs = np.where(np.diag(r) >= 0.0, 1.0, -1.0)
    return q * signs[None, :]


class EF21E8Compressor:
    """EF21 error-feedback state wrapper over rotated Conway-Sloane E8 quantization."""

    def __init__(
        self,
        shape: tuple[int, ...],
        scale: float = 0.25,
        rotation_seed: int = 20261228,
        dynamic_rms_scale: bool = False,
    ) -> None:
        self._shape = shape
        self._scale = scale
        self._dynamic_rms = dynamic_rms_scale
        self._rot = random_orthogonal_8d(rotation_seed)
        self._state = np.zeros(shape, dtype=np.float64)

    def step(self, target: np.ndarray) -> np.ndarray:
        residual = target - self._state
        rms = float(np.sqrt(np.mean(residual * residual)))
        eff_scale = max(self._scale * rms, 1e-15) if self._dynamic_rms else self._scale
        flat = residual.reshape(-1)
        pad = (8 - (flat.size % 8)) % 8
        if pad:
            flat = np.concatenate([flat, np.zeros(pad, dtype=np.float64)])
        blocks = flat.reshape(-1, 8) @ self._rot
        q_rot = quantize_e8(blocks, scale=eff_scale)
        q_back = (q_rot @ self._rot.T).reshape(-1)
        if pad:
            q_back = q_back[:-pad]
        self._state = self._state + q_back.reshape(self._shape)
        return self._state.copy()
