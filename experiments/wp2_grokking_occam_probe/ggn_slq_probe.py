"""Matrix-free Generalized Gauss-Newton (GGN) operator & Neumaier Stochastic Lanczos Quadrature.

Clean-room MIT implementation matching `docs/IMPLEMENTATION_PLAN.md` §4.2.3:
  - Uses Neumaier compensated inner products inside Lanczos tridiagonalization with full
    Gram-Schmidt reorthogonalization across the `m <= 16` Krylov vectors.
  - Because `G_GGN = J^T H_out J` is positive-semidefinite whenever the output-level loss
    Hessian `H_out` is PSD, `log det(G_GGN + eps * I)` is strictly real and well-defined
    even at non-convex parameter points where the raw Hessian has negative eigenvalues.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable
import numpy as np


def neumaier_dot(x: np.ndarray, y: np.ndarray) -> float:
    """Deterministic Neumaier compensated inner product for 1D float64 arrays."""
    prods = (x.reshape(-1).astype(np.float64)) * (y.reshape(-1).astype(np.float64))
    total = 0.0
    comp = 0.0
    for val in prods:
        t = total + float(val)
        if abs(total) >= abs(float(val)):
            comp += (total - t) + float(val)
        else:
            comp += (float(val) - t) + total
        total = t
    return total + comp


@dataclass(frozen=True)
class GGNSLQReport:
    half_log_det: float
    lambda_max: float
    lambda_min_ritz: float
    trace_est: float
    hvp_calls: int


def lanczos_tridiagonal(
    matvec: Callable[[np.ndarray], np.ndarray],
    v0: np.ndarray,
    steps: int = 12,
) -> tuple[np.ndarray, int]:
    """Full-reorthogonalized Lanczos returning symmetric tridiagonal matrix `T_k`."""
    norm0 = float(np.sqrt(max(neumaier_dot(v0, v0), 0.0)))
    if norm0 <= 1e-15:
        return np.zeros((1, 1), dtype=np.float64), 0
    q = v0.astype(np.float64) / norm0
    basis: list[np.ndarray] = [q]
    alphas: list[float] = []
    betas: list[float] = []
    hvp_calls = 0

    for k in range(steps):
        w = matvec(basis[k]).astype(np.float64)
        hvp_calls += 1
        if k > 0:
            w = w - betas[k - 1] * basis[k - 1]
        alpha = neumaier_dot(basis[k], w)
        w = w - alpha * basis[k]
        # Two-pass full reorthogonalization for numerical stability
        for _ in range(2):
            for prev in basis:
                proj = neumaier_dot(prev, w)
                w = w - proj * prev
        alphas.append(alpha)
        beta = float(np.sqrt(max(neumaier_dot(w, w), 0.0)))
        if beta <= 1e-13 or k == steps - 1:
            break
        betas.append(beta)
        basis.append(w / beta)

    m_eff = len(alphas)
    t_mat = np.diag(np.array(alphas, dtype=np.float64))
    for i, b_val in enumerate(betas):
        t_mat[i, i + 1] = b_val
        t_mat[i + 1, i] = b_val
    return t_mat, hvp_calls


def estimate_ggn_occam_slq(
    ggn_matvec: Callable[[np.ndarray], np.ndarray],
    dim: int,
    epsilon: float = 1e-4,
    num_probes: int = 4,
    lanczos_steps: int = 12,
    seed: int = 20261228,
) -> GGNSLQReport:
    """Stochastic Lanczos Quadrature for `0.5 * log det(G_GGN + eps * I)` and `lambda_max`."""
    if epsilon <= 0.0:
        raise ValueError("Damping epsilon must be strictly positive")
    rng = np.random.default_rng(seed)

    def damped_op(v: np.ndarray) -> np.ndarray:
        return ggn_matvec(v) + epsilon * v

    logdet_estimates: list[float] = []
    trace_estimates: list[float] = []
    max_ritz = 0.0
    min_ritz = float("inf")
    total_hvps = 0

    for _ in range(num_probes):
        # Rademacher +-1 probe vector with exact squared norm = dim
        z = np.where(rng.integers(0, 2, size=dim) == 0, -1.0, 1.0).astype(np.float64)
        t_mat, hvps = lanczos_tridiagonal(damped_op, z, steps=lanczos_steps)
        total_hvps += hvps
        eigvals, eigvecs = np.linalg.eigh(t_mat)
        eigvals_clamped = np.maximum(eigvals, epsilon)
        weights = eigvecs[0, :] ** 2  # quadrature weights sum to 1

        quad_log = float(dim) * float(np.sum(weights * np.log(eigvals_clamped)))
        quad_tr = float(dim) * float(np.sum(weights * (eigvals_clamped - epsilon)))
        logdet_estimates.append(0.5 * quad_log)
        trace_estimates.append(quad_tr)

        raw_max = float(np.max(eigvals) - epsilon)
        raw_min = float(np.min(eigvals) - epsilon)
        if raw_max > max_ritz:
            max_ritz = raw_max
        if raw_min < min_ritz:
            min_ritz = raw_min

    return GGNSLQReport(
        half_log_det=float(np.mean(logdet_estimates)),
        lambda_max=max(0.0, max_ritz),
        lambda_min_ritz=max(0.0, min_ritz if min_ritz != float("inf") else 0.0),
        trace_est=float(np.mean(trace_estimates)),
        hvp_calls=total_hvps,
    )


def make_lora_ggn_matvec(
    b_mat: np.ndarray,
    a_mat: np.ndarray,
    x_cal: np.ndarray,
) -> Callable[[np.ndarray], np.ndarray]:
    """Matrix-free GGN operator on flattened LoRA parameters `[vec(B), vec(A)]` for linear/MSE model.

    Forward map: `Y_hat = X_cal @ (B @ A)^T` with MSE loss `0.5 / N * ||Y_hat - Y||_F^2`.
    Jacobian-vector product: `dY = X_cal @ (dB @ A + B @ dA)^T`.
    Adjoint VJP: `G_out = (1 / N) * (dY^T @ X_cal)`, yielding `gB = G_out @ A^T`, `gA = B^T @ G_out`.
    Guaranteed positive-semidefinite (`<v, G_GGN v> = (1/N) ||dY||_F^2 >= 0`).
    """
    d_out, rank = b_mat.shape
    _, d_in = a_mat.shape
    n_B = d_out * rank
    n_cal = float(max(x_cal.shape[0], 1))

    def matvec(vec: np.ndarray) -> np.ndarray:
        db = vec[:n_B].reshape(d_out, rank)
        da = vec[n_B:].reshape(rank, d_in)
        delta_w_v = db @ a_mat + b_mat @ da          # (d_out, d_in)
        dy = x_cal @ delta_w_v.T                     # (N, d_out) — JVP
        g_out = (dy.T @ x_cal) / n_cal               # (d_out, d_in) — VJP
        gb = g_out @ a_mat.T
        ga = b_mat.T @ g_out
        return np.concatenate([gb.reshape(-1), ga.reshape(-1)])

    return matvec
