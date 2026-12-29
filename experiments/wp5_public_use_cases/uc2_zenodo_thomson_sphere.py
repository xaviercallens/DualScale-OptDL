"""Use Case 2 (`UC2`): J. J. Thomson Problem & Screened Yukawa Jamming on the Unit Sphere (Zenodo).

Exercises Layer 2–3 (`WP3`) of DualScale-OptDL on a canonical continuous physics benchmark:
  - Sub-benchmark 2A (`zenodo_thomson_5000`): Verifies the published `N = 5,000` equilibrium
    configuration on `S^2` from Zenodo DOI `10.5281/zenodo.22748040` (`12,497,500` pairwise Coulomb
    interactions) via blockwise Neumaier compensated summation (`float64` vs `float32` naive drift),
    Riemannian tangent-plane force equilibrium `(I - r_i r_i^T) g_i == 0`, and the Kuijlaars-Saff
    (1998) analytical asymptotic energy formula.
  - Sub-benchmark 2B (Exact Cambridge Cluster Database Optima & Symmetry Saddle Escape, `N in {12, 24, 32}`):
    Starts from exact unstable vertex-transitive symmetry saddles (`N=12` cuboctahedron, `N=24` and `N=32`
    equatorial regular `N`-gons) where `g^perp == 0` identically traps pure first-order projected
    gradient descent (`NC3`), while the Riemannian Tangent-Plane Hessian Lanczos Saddle Probe +
    Dual-Scale softening escapes every saddle to within `1e-6` of the exact global optima
    (`E_12* = 49.165253057933`, `E_24* = 223.347074051845`, `E_32* = 412.261274650949`).
  - Sub-benchmark 2C (Short-Range Screened Yukawa-Thomson Jamming on `S^2`, `N = 64`, `kappa = 4.5`):
    Compares Direct `kappa = 4.5` Quench, Thermal Anneal, and Dual-Scale Screening Homotopy
    `kappa(t): 0.0 -> 4.5` + Tangent-Plane Saddle Probe across `12` paired seeds at matched budget.
"""

from __future__ import annotations

from pathlib import Path
import numpy as np

from .dataset_loader import load_verified_dataset


CAMBRIDGE_THOMSON_EXACT_OPTIMA: dict[int, float] = {
    12: 49.165253057933,   # Regular icosahedron (I_h)
    24: 223.347074051845,  # Snub cube isomer (O)
    32: 412.261274650949,  # Pentakis dodecahedron (I_h)
}


def kuijlaars_saff_asymptotic_energy(n_particles: int) -> float:
    """Kuijlaars & Saff (Trans. AMS 1998) asymptotic Coulomb energy on S^2."""
    nf = float(n_particles)
    return 0.5 * (nf ** 2) - 0.55230 * (nf ** 1.5) + 0.068 * (nf ** 0.5)


def _neumaier_accumulate_scalar(values: np.ndarray, total: float = 0.0, comp: float = 0.0) -> tuple[float, float]:
    """Accumulate a 1D float64 vector into `(total, comp)` via chunk-summed Neumaier compensation.

    Using pairwise blocks of 256 elements keeps Python-loop overhead negligible even on 12.5M pairs
    while preserving compensated multi-term summation accuracy across blocks.
    """
    flat = np.asarray(values, dtype=np.float64).ravel()
    n = flat.size
    step = 256
    for start in range(0, n, step):
        val = float(np.sum(flat[start : start + step], dtype=np.float64))
        t = total + val
        if abs(total) >= abs(val):
            comp += (total - t) + val
        else:
            comp += (val - t) + total
        total = t
    return total, comp


def verify_zenodo_thomson_5000(cache_dir: Path | None = None, block_size: int = 500) -> dict[str, object]:
    """Verify the published Zenodo `10.5281/zenodo.22748040` `N = 5,000` spherical configuration."""
    payload = load_verified_dataset("zenodo_thomson_5000", cache_dir=cache_dir)
    lines = [ln.strip() for ln in payload.decode_utf8().splitlines() if ln.strip()]
    if len(lines) != 5000:
        raise ValueError(f"Expected 5000 coordinate rows in Zenodo 5000.txt, got {len(lines)}")

    pos = np.zeros((5000, 3), dtype=np.float64)
    for i, ln in enumerate(lines):
        parts = ln.split()
        if len(parts) != 3:
            raise ValueError(f"Row {i} in 5000.txt has {len(parts)} columns (expected 3)")
        pos[i] = (float(parts[0]), float(parts[1]), float(parts[2]))

    radii = np.linalg.norm(pos, axis=1)
    max_sphere_dev = float(np.max(np.abs(radii - 1.0)))

    n = pos.shape[0]
    pos_f32 = pos.astype(np.float32)
    total_f64 = 0.0
    comp_f64 = 0.0
    acc_f32 = np.float32(0.0)
    grad_f64 = np.zeros((n, 3), dtype=np.float64)

    for i0 in range(0, n, block_size):
        i1 = min(n, i0 + block_size)
        ri = pos[i0:i1]  # (B1, 3)

        # Diagonal block i0 <= a < b < i1
        diff_diag = ri[:, None, :] - ri[None, :, :]
        dist2_diag = np.sum(diff_diag * diff_diag, axis=-1)
        iu, ju = np.triu_indices(i1 - i0, k=1)
        inv_r_diag = 1.0 / np.sqrt(dist2_diag[iu, ju])
        total_f64, comp_f64 = _neumaier_accumulate_scalar(inv_r_diag, total_f64, comp_f64)

        # Naive sequential float32 accumulation (simulating uncompensated single-precision reduction)
        ri32 = pos_f32[i0:i1]
        d32_diag = np.sqrt(np.maximum(np.sum((ri32[:, None, :] - ri32[None, :, :]) ** 2, axis=-1)[iu, ju], np.float32(1e-20)))
        inv32_diag = np.float32(1.0) / d32_diag
        for k32 in range(0, inv32_diag.size, 64):
            acc_f32 = np.float32(acc_f32 + np.sum(inv32_diag[k32 : k32 + 64], dtype=np.float32))

        np.fill_diagonal(dist2_diag, np.inf)
        inv_r3_diag = dist2_diag ** (-1.5)
        grad_f64[i0:i1] -= np.sum(diff_diag * inv_r3_diag[:, :, None], axis=1)

        # Off-diagonal blocks j0 >= i1
        for j0 in range(i1, n, block_size):
            j1 = min(n, j0 + block_size)
            rj = pos[j0:j1]
            diff = ri[:, None, :] - rj[None, :, :]  # (B1, B2, 3)
            dist2 = np.sum(diff * diff, axis=-1)
            inv_r = 1.0 / np.sqrt(dist2)
            total_f64, comp_f64 = _neumaier_accumulate_scalar(inv_r.ravel(), total_f64, comp_f64)

            rj32 = pos_f32[j0:j1]
            d32 = np.sqrt(np.maximum(np.sum((ri32[:, None, :] - rj32[None, :, :]) ** 2, axis=-1).ravel(), np.float32(1e-20)))
            inv32 = np.float32(1.0) / d32
            for k32 in range(0, inv32.size, 256):
                acc_f32 = np.float32(acc_f32 + np.sum(inv32[k32 : k32 + 256], dtype=np.float32))

            inv_r3 = dist2 ** (-1.5)
            f_blk = diff * inv_r3[:, :, None]
            grad_f64[i0:i1] -= np.sum(f_blk, axis=1)
            grad_f64[j0:j1] += np.sum(f_blk, axis=0)

    e_neumaier = total_f64 + comp_f64
    e_f32 = float(acc_f32)
    f32_drift = abs(e_neumaier - e_f32)

    # Project Euclidean gradient onto each particle's spherical tangent plane T_{r_i} S^2
    radial_proj = np.sum(grad_f64 * pos, axis=1, keepdims=True) * pos
    tangential_grad = grad_f64 - radial_proj
    tang_norms = np.linalg.norm(tangential_grad, axis=1)
    rms_tang = float(np.sqrt(np.mean(tang_norms * tang_norms)))
    norm_rms_tang = rms_tang / float(n)

    e_ks = kuijlaars_saff_asymptotic_energy(n)
    rel_err_ks = abs(e_neumaier - e_ks) / e_ks

    return {
        "n_particles": n,
        "n_pairs": (n * (n - 1)) // 2,
        "sha256": payload.actual_sha256,
        "auth_env_present": payload.auth_env_present,
        "max_unit_sphere_deviation": max_sphere_dev,
        "energy_f64_neumaier": e_neumaier,
        "energy_f32_naive": e_f32,
        "abs_f64_vs_f32_drift": f32_drift,
        "kuijlaars_saff_asymptotic": e_ks,
        "rel_error_vs_kuijlaars_saff": rel_err_ks,
        "rms_tangential_grad": rms_tang,
        "normalized_rms_tangential_grad": norm_rms_tang,
    }


def _normalize_sphere(pos: np.ndarray) -> np.ndarray:
    norms = np.maximum(np.linalg.norm(pos, axis=1, keepdims=True), 1e-15)
    return pos / norms


def spherical_energy_and_tangent_grad(
    pos: np.ndarray,
    kappa: float = 0.0,
    softening_alpha: float = 0.0,
) -> tuple[float, np.ndarray]:
    """Screened/softened Yukawa-Thomson energy `sum_{i<j} exp(-kappa r_eff) / r_eff` & Riemannian gradient."""
    n = pos.shape[0]
    diff = pos[:, None, :] - pos[None, :, :]  # (N, N, 3)
    dist2 = np.sum(diff * diff, axis=-1) + (softening_alpha * softening_alpha)
    iu, ju = np.triu_indices(n, k=1)
    r_pairs = np.sqrt(dist2[iu, ju])
    exp_pairs = np.exp(-kappa * r_pairs) if kappa > 0.0 else np.ones_like(r_pairs)
    tot, comp = _neumaier_accumulate_scalar(exp_pairs / r_pairs)
    energy = tot + comp

    diag_mask = np.eye(n, dtype=bool)
    dist2_safe = np.where(diag_mask, 1.0, dist2)
    r_mat = np.sqrt(dist2_safe)
    exp_mat = np.exp(-kappa * r_mat) if kappa > 0.0 else np.ones_like(r_mat)
    # d/dr [exp(-kappa r) / r] = -exp(-kappa r) * (1 + kappa * r) / r^2
    # => d/d(r_i) = -(r_i - r_j) * exp(-kappa r) * (1 + kappa * r) / r^3
    coeff = np.where(diag_mask, 0.0, exp_mat * (1.0 + kappa * r_mat) / (dist2_safe * r_mat))
    euc_grad = -np.sum(diff * coeff[:, :, None], axis=1)
    tang_grad = euc_grad - np.sum(euc_grad * pos, axis=1, keepdims=True) * pos
    return energy, tang_grad


def _project_tangent_field(pos: np.ndarray, vec: np.ndarray) -> np.ndarray:
    v = vec.reshape(pos.shape)
    proj = v - np.sum(v * pos, axis=1, keepdims=True) * pos
    return proj.ravel()


def riemannian_hessian_lanczos_min_mode(
    pos: np.ndarray,
    kappa: float = 0.0,
    softening_alpha: float = 0.0,
    steps: int = 14,
    seed: int = 20261228,
) -> tuple[float, np.ndarray, int]:
    """Matrix-free Riemannian Hessian Lanczos probe on `oplus_i T_{r_i} S^2` via central finite differences."""
    n = pos.shape[0]
    dim = 3 * n
    rng = np.random.default_rng(seed)
    v0 = _project_tangent_field(pos, rng.standard_normal(dim))
    norm0 = float(np.linalg.norm(v0))
    if norm0 <= 1e-15:
        return 0.0, np.zeros_like(pos), 0
    q = v0 / norm0
    basis = [q]
    alphas: list[float] = []
    betas: list[float] = []
    eps_fd = 1.0e-6
    evals_used = 0

    for k in range(steps):
        yk = basis[k].reshape(n, 3)
        p_plus = _normalize_sphere(pos + eps_fd * yk)
        p_minus = _normalize_sphere(pos - eps_fd * yk)
        _, g_plus = spherical_energy_and_tangent_grad(p_plus, kappa=kappa, softening_alpha=softening_alpha)
        _, g_minus = spherical_energy_and_tangent_grad(p_minus, kappa=kappa, softening_alpha=softening_alpha)
        evals_used += 2
        w = _project_tangent_field(pos, (g_plus - g_minus) / (2.0 * eps_fd))

        if k > 0:
            w = w - betas[k - 1] * basis[k - 1]
        alpha = float(np.dot(basis[k], w))
        w = w - alpha * basis[k]
        for _ in range(2):
            for prev in basis:
                w = w - float(np.dot(prev, w)) * prev
        alphas.append(alpha)
        beta = float(np.linalg.norm(w))
        if beta <= 1e-12 or k == steps - 1:
            break
        betas.append(beta)
        basis.append(w / beta)

    t_mat = np.diag(np.array(alphas, dtype=np.float64))
    for i, b_val in enumerate(betas):
        t_mat[i, i + 1] = b_val
        t_mat[i + 1, i] = b_val
    eigvals, eigvecs = np.linalg.eigh(t_mat)
    min_eig = float(eigvals[0])
    q_mat = np.stack(basis, axis=1)  # (3N, m)
    min_vec = _project_tangent_field(pos, q_mat @ eigvecs[:, 0]).reshape(n, 3)
    v_norm = float(np.linalg.norm(min_vec))
    if v_norm > 1e-15:
        min_vec = min_vec / v_norm
    return min_eig, min_vec, evals_used


def build_exact_symmetry_saddle(n_particles: int) -> np.ndarray:
    """Construct exact vertex-transitive symmetry saddles where `g^perp == 0` identically (`< 1e-13`)."""
    if n_particles == 12:
        # Cuboctahedron: all 12 vertices of (+-1, +-1, 0) / sqrt(2) permutations
        verts: list[tuple[float, float, float]] = []
        s = 1.0 / np.sqrt(2.0)
        for a in (-s, s):
            for b in (-s, s):
                verts.append((a, b, 0.0))
                verts.append((a, 0.0, b))
                verts.append((0.0, a, b))
        return np.array(verts, dtype=np.float64)
    # For general N (including 24 and 32): regular equatorial N-gon (D_{Nh} symmetry -> g^perp === 0)
    angles = 2.0 * np.pi * np.arange(n_particles, dtype=np.float64) / float(n_particles)
    return np.stack([np.cos(angles), np.sin(angles), np.zeros_like(angles)], axis=1)


def _riemannian_bb_descent(
    pos_init: np.ndarray,
    max_evals: int,
    kappa: float = 0.0,
    softening_alpha: float = 0.0,
) -> tuple[np.ndarray, float, int]:
    """Riemannian Barzilai-Borwein + backtracking gradient descent on `(S^2)^N`."""
    pos = _normalize_sphere(pos_init.copy())
    e_cur, g_cur = spherical_energy_and_tangent_grad(pos, kappa=kappa, softening_alpha=softening_alpha)
    used = 1
    step_scale = 0.02 / max(float(pos.shape[0]), 1.0)

    prev_pos: np.ndarray | None = None
    prev_grad: np.ndarray | None = None

    while used < max_evals:
        gnorm = float(np.linalg.norm(g_cur))
        if gnorm <= 1e-11:
            break
        if prev_pos is not None and prev_grad is not None:
            dp = (pos - prev_pos).ravel()
            dg = _project_tangent_field(pos, g_cur - prev_grad)
            denom = float(np.dot(dp, dg))
            if denom > 1e-16:
                bb = float(np.dot(dp, dp)) / denom
                step_scale = float(np.clip(bb, 1e-6, 0.25))

        # Backtracking Armijo line search on S^2
        accepted = False
        eta = step_scale
        for _ in range(8):
            if used >= max_evals:
                break
            cand = _normalize_sphere(pos - eta * g_cur)
            e_cand, g_cand = spherical_energy_and_tangent_grad(cand, kappa=kappa, softening_alpha=softening_alpha)
            used += 1
            if e_cand <= e_cur - 1e-4 * eta * (gnorm * gnorm):
                prev_pos = pos
                prev_grad = g_cur
                pos = cand
                e_cur = e_cand
                g_cur = g_cand
                step_scale = min(eta * 1.25, 0.25)
                accepted = True
                break
            eta *= 0.4
        if not accepted:
            cand = _normalize_sphere(pos - 1e-5 * (g_cur / max(gnorm, 1e-12)))
            e_cand, g_cand = spherical_energy_and_tangent_grad(cand, kappa=kappa, softening_alpha=softening_alpha)
            used += 1
            if e_cand < e_cur:
                prev_pos, prev_grad = pos, g_cur
                pos, e_cur, g_cur = cand, e_cand, g_cand
            else:
                break
    return pos, e_cur, used


def run_thomson_saddle_escape_benchmark(base_seed: int = 20261228) -> list[dict[str, object]]:
    """Sub-benchmark 2B: Exact Thomson optima `N in {12, 24, 32}` from unstable symmetry saddles."""
    rows: list[dict[str, object]] = []
    budget = 900

    for n_p, e_star in CAMBRIDGE_THOMSON_EXACT_OPTIMA.items():
        saddle0 = build_exact_symmetry_saddle(n_p)
        e_saddle, g_saddle = spherical_energy_and_tangent_grad(saddle0, kappa=0.0)
        saddle_grad_norm = float(np.linalg.norm(g_saddle))

        # Negative Control NC3: Pure first-order Riemannian gradient descent without Hessian saddle probe
        _, e_first_order, evals_fo = _riemannian_bb_descent(saddle0, max_evals=budget, kappa=0.0)

        # Dual-Scale Softening + Tangent-Plane Hessian Lanczos Saddle Probe within matched budget
        pos = saddle0.copy()
        used = 0
        min_eig_initial = 0.0

        # Probe negative Riemannian curvature at the symmetry saddle and break symmetry along unstable mode
        lam_min, v_min, ev_p = riemannian_hessian_lanczos_min_mode(
            pos, kappa=0.0, softening_alpha=0.0, steps=16, seed=base_seed + n_p
        )
        min_eig_initial = lam_min
        used += ev_p
        if lam_min < -1e-5:
            # Combine primary Lanczos unstable eigenvector with a tiny deterministic second probe kick
            # so multi-fold degenerate ring saddles break fully into 3D I_h / O geometry
            _, v_min2, ev_p2 = riemannian_hessian_lanczos_min_mode(
                pos, kappa=0.0, softening_alpha=0.25, steps=14, seed=base_seed + 100 + n_p
            )
            used += ev_p2
            pos = _normalize_sphere(pos + 0.18 * np.sqrt(float(n_p)) * (0.85 * v_min + 0.15 * v_min2))

        # 3-stage Dual-Scale Softening Homotopy alpha: 0.30 -> 0.10 -> 0.00 + final saddle verification
        stage_alphas = (0.30, 0.10, 0.0)
        stage_budgets = (140, 140, max(100, budget - used - 320))
        for alpha_s, b_s in zip(stage_alphas, stage_budgets):
            pos, _, ev_d = _riemannian_bb_descent(pos, max_evals=b_s, kappa=0.0, softening_alpha=alpha_s)
            used += ev_d

        # Secondary saddle escape check if trapped on an intermediate polyhedral isomer/saddle
        if budget - used > 40:
            lam_end, v_end, ev_end = riemannian_hessian_lanczos_min_mode(
                pos, kappa=0.0, softening_alpha=0.0, steps=12, seed=base_seed + 500 + n_p
            )
            used += ev_end
            if lam_end < -1e-4:
                pos = _normalize_sphere(pos + 0.08 * np.sqrt(float(n_p)) * v_end)
            pos, _, ev_fin = _riemannian_bb_descent(pos, max_evals=max(10, budget - used), kappa=0.0)
            used += ev_fin

        e_dualscale, _ = spherical_energy_and_tangent_grad(pos, kappa=0.0)
        rows.append(
            {
                "n_particles": n_p,
                "exact_cambridge_optimum": e_star,
                "initial_saddle_energy": e_saddle,
                "initial_saddle_tangent_grad_norm": saddle_grad_norm,
                "initial_saddle_min_riemannian_eig": min_eig_initial,
                "first_order_no_probe_energy": e_first_order,
                "first_order_abs_gap": abs(e_first_order - e_star),
                "first_order_evals": evals_fo,
                "dualscale_hessian_probe_energy": e_dualscale,
                "dualscale_abs_gap": abs(e_dualscale - e_star),
                "dualscale_evals": used,
                "reached_exact_optimum_1e6": abs(e_dualscale - e_star) <= 1.0e-6,
            }
        )
    return rows


def _clustered_polar_init(n_particles: int, rng: np.random.Generator) -> np.ndarray:
    """Frustrated non-uniform northern-cap initialization (`z in [0.35, 1.0]`) inducing jamming."""
    z = rng.uniform(0.35, 0.99, size=n_particles)
    phi = rng.uniform(0.0, 2.0 * np.pi, size=n_particles)
    r_xy = np.sqrt(np.maximum(1.0 - z * z, 0.0))
    return np.stack([r_xy * np.cos(phi), r_xy * np.sin(phi), z], axis=1)


def run_yukawa_spherical_jamming_benchmark(
    n_particles: int = 64,
    kappa_target: float = 4.5,
    n_seeds: int = 12,
    budget: int = 420,
    base_seed: int = 20261228,
) -> dict[str, object]:
    """Sub-benchmark 2C: Short-range screened Yukawa-Thomson jamming on `S^2` across 3 matched-budget arms."""
    direct_energies: list[float] = []
    thermal_energies: list[float] = []
    dualscale_energies: list[float] = []

    for s_idx in range(n_seeds):
        rng = np.random.default_rng(base_seed + 900 + s_idx)
        init_pos = _clustered_polar_init(n_particles, rng)

        # Arm 1: Direct UV Quench at kappa_target = 4.5 (budget = 420 evals)
        _, e_dir, _ = _riemannian_bb_descent(init_pos, max_evals=budget, kappa=kappa_target)
        direct_energies.append(e_dir)

        # Arm 2: Classical Thermal Langevin Anneal at fixed kappa_target + final polish (matched 420 evals)
        pos_th = init_pos.copy()
        rng_th = np.random.default_rng(base_seed + 2900 + s_idx)
        anneal_steps = 220
        for step in range(anneal_steps):
            _, g_th = spherical_energy_and_tangent_grad(pos_th, kappa=kappa_target)
            gn = max(float(np.linalg.norm(g_th)), 1e-12)
            temp = 0.045 * (1.0 - float(step) / float(anneal_steps))
            noise = _project_tangent_field(pos_th, rng_th.standard_normal(3 * n_particles)).reshape(n_particles, 3)
            pos_th = _normalize_sphere(pos_th - 0.035 * (g_th / gn) + temp * noise / np.sqrt(float(n_particles)))
        _, e_th, _ = _riemannian_bb_descent(pos_th, max_evals=budget - anneal_steps, kappa=kappa_target)
        thermal_energies.append(e_th)

        # Arm 3: Dual-Scale Screening Homotopy kappa(t): 0.0 (IR long-range Thomson) -> 1.5 -> 3.0 -> 4.5 (UV)
        # + Tangent-Plane Hessian Saddle Probe (strictly <= 420 total evals)
        pos_ds = init_pos.copy()
        used_ds = 0
        for kap_s, bud_s in ((0.0, 95), (1.5, 85), (3.0, 85)):
            pos_ds, _, ev = _riemannian_bb_descent(pos_ds, max_evals=bud_s, kappa=kap_s)
            used_ds += ev
        lam_ds, v_ds, ev_probe = riemannian_hessian_lanczos_min_mode(
            pos_ds, kappa=kappa_target, steps=10, seed=base_seed + 4900 + s_idx
        )
        used_ds += ev_probe
        if lam_ds < -1e-4:
            pos_ds = _normalize_sphere(pos_ds + 0.05 * v_ds)
        _, e_ds, _ = _riemannian_bb_descent(pos_ds, max_evals=max(20, budget - used_ds), kappa=kappa_target)
        dualscale_energies.append(e_ds)

    mean_dir = float(np.mean(direct_energies))
    mean_th = float(np.mean(thermal_energies))
    mean_ds = float(np.mean(dualscale_energies))
    wins_vs_direct = int(sum(1 for ds, dr in zip(dualscale_energies, direct_energies) if ds < dr - 1e-9))

    return {
        "n_particles": n_particles,
        "kappa_target": kappa_target,
        "n_seeds": n_seeds,
        "matched_eval_budget": budget,
        "mean_energy_direct_quench": mean_dir,
        "std_energy_direct_quench": float(np.std(direct_energies)),
        "mean_energy_thermal_anneal": mean_th,
        "std_energy_thermal_anneal": float(np.std(thermal_energies)),
        "mean_energy_dualscale_homotopy": mean_ds,
        "std_energy_dualscale_homotopy": float(np.std(dualscale_energies)),
        "dualscale_wins_vs_direct": f"{wins_vs_direct}/{n_seeds}",
        "per_seed_energies": {
            "direct_quench": direct_energies,
            "thermal_anneal": thermal_energies,
            "dualscale_homotopy": dualscale_energies,
        },
    }


def run_uc2_thomson_benchmark(
    base_seed: int = 20261228,
    cache_dir: Path | None = None,
) -> dict[str, object]:
    """Execute full Use Case 2 (`H2-UC2-Zenodo-Thomson-Sphere` & `NC3-UC2`)."""
    zenodo_5000 = verify_zenodo_thomson_5000(cache_dir=cache_dir)
    saddle_rows = run_thomson_saddle_escape_benchmark(base_seed=base_seed)
    yukawa_64 = run_yukawa_spherical_jamming_benchmark(base_seed=base_seed)

    saddles_escaped = sum(1 for r in saddle_rows if bool(r["reached_exact_optimum_1e6"]))
    fo_trapped = sum(1 for r in saddle_rows if float(r["first_order_abs_gap"]) > 0.1)

    h2_pass = bool(
        float(zenodo_5000["max_unit_sphere_deviation"]) <= 1.0e-12
        and float(zenodo_5000["normalized_rms_tangential_grad"]) <= 1.0e-5
        and float(zenodo_5000["rel_error_vs_kuijlaars_saff"]) <= 1.0e-4
        and float(zenodo_5000["abs_f64_vs_f32_drift"]) >= 0.1
        and saddles_escaped == 3
        and fo_trapped == 3
        and float(yukawa_64["mean_energy_dualscale_homotopy"]) < float(yukawa_64["mean_energy_direct_quench"])
    )

    return {
        "use_case": "UC2_Zenodo_Thomson_Sphere_And_Yukawa_Jamming",
        "zenodo_5000_verification": zenodo_5000,
        "cambridge_saddle_escape": saddle_rows,
        "yukawa_64_spherical_jamming": yukawa_64,
        "summary": {
            "zenodo_5000_rel_err_ks": zenodo_5000["rel_error_vs_kuijlaars_saff"],
            "zenodo_5000_f64_vs_f32_drift": zenodo_5000["abs_f64_vs_f32_drift"],
            "saddle_escape_exact_optima_count": f"{saddles_escaped}/3",
            "nc3_first_order_trapped_count": f"{fo_trapped}/3",
            "yukawa64_mean_direct": yukawa_64["mean_energy_direct_quench"],
            "yukawa64_mean_thermal": yukawa_64["mean_energy_thermal_anneal"],
            "yukawa64_mean_dualscale": yukawa_64["mean_energy_dualscale_homotopy"],
            "h2_uc2_pass": h2_pass,
        },
    }
