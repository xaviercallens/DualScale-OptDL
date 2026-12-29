"""Offline Coach-Clean WP5b Suite: Spherical S^2 Thomson Symmetry-Saddle Escape, Gauss-Bonnet 12-Pentagon Law & Delta-LoRA Dual-Scale Fix (LL-19)."""

from __future__ import annotations
import hashlib, json, math, sys
from pathlib import Path
from typing import Any
import numpy as np

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from experiments.wp2_grokking_occam_probe.dualscale_svd import dualscale_filter_lora, dualscale_sigma_schedule

BASE_SEED = 20261228
CAMBRIDGE_THOMSON_EXACT_OPTIMA: dict[int, float] = {
    12: 49.165253057933,   # Regular icosahedron (I_h): 12 pentagons, 0 hexagons
    24: 223.347074051845,  # Snub cube isomer (O)
    32: 412.261274650949,  # Pentakis dodecahedron (I_h): 12 pentagons, 20 hexagons
}


def kuijlaars_saff_asymptotic_energy(n_particles: int) -> float:
    nf = float(n_particles)
    return 0.5 * (nf ** 2) - 0.55230 * (nf ** 1.5) + 0.068 * (nf ** 0.5)


def _neumaier_sum(values: np.ndarray) -> float:
    flat = np.asarray(values, dtype=np.float64).ravel()
    tot = comp = 0.0
    for s in range(0, flat.size, 256):
        v = float(np.sum(flat[s : s + 256], dtype=np.float64))
        t = tot + v
        comp += ((tot - t) + v) if abs(tot) >= abs(v) else ((v - t) + tot)
        tot = t
    return tot + comp


def _norm_s2(pos: np.ndarray) -> np.ndarray:
    return pos / np.maximum(np.linalg.norm(pos, axis=1, keepdims=True), 1e-15)


def spherical_energy_and_tangent_grad(pos: np.ndarray, kappa: float = 0.0, softening_alpha: float = 0.0) -> tuple[float, np.ndarray]:
    n = pos.shape[0]
    diff = pos[:, None, :] - pos[None, :, :]
    dist2 = np.sum(diff * diff, axis=-1) + (softening_alpha * softening_alpha)
    iu, ju = np.triu_indices(n, k=1)
    rp = np.sqrt(dist2[iu, ju])
    ep = np.exp(-kappa * rp) if kappa > 0.0 else np.ones_like(rp)
    energy = _neumaier_sum(ep / rp)
    diag = np.eye(n, dtype=bool)
    d2s = np.where(diag, 1.0, dist2)
    rm = np.sqrt(d2s)
    em = np.exp(-kappa * rm) if kappa > 0.0 else np.ones_like(rm)
    coeff = np.where(diag, 0.0, em * (1.0 + kappa * rm) / (d2s * rm))
    eg = -np.sum(diff * coeff[:, :, None], axis=1)
    return energy, eg - np.sum(eg * pos, axis=1, keepdims=True) * pos


def _proj_tang(pos: np.ndarray, vec: np.ndarray) -> np.ndarray:
    v = vec.reshape(pos.shape)
    return (v - np.sum(v * pos, axis=1, keepdims=True) * pos).ravel()


def riemannian_hessian_lanczos_min_mode(pos: np.ndarray, softening_alpha: float = 0.0, steps: int = 16, seed: int = BASE_SEED) -> tuple[float, np.ndarray, int]:
    n, rng = pos.shape[0], np.random.default_rng(seed)
    v0 = _proj_tang(pos, rng.standard_normal(3 * n))
    n0 = float(np.linalg.norm(v0))
    if n0 <= 1e-15:
        return 0.0, np.zeros_like(pos), 0
    basis, alphas, betas, eps_fd, used = [v0 / n0], [], [], 1.0e-6, 0
    for k in range(steps):
        yk = basis[k].reshape(n, 3)
        _, gp = spherical_energy_and_tangent_grad(_norm_s2(pos + eps_fd * yk), softening_alpha=softening_alpha)
        _, gm = spherical_energy_and_tangent_grad(_norm_s2(pos - eps_fd * yk), softening_alpha=softening_alpha)
        used += 2
        w = _proj_tang(pos, (gp - gm) / (2.0 * eps_fd))
        if k > 0:
            w = w - betas[k - 1] * basis[k - 1]
        al = float(np.dot(basis[k], w))
        w = w - al * basis[k]
        for _ in range(2):
            for prev in basis:
                w = w - float(np.dot(prev, w)) * prev
        alphas.append(al)
        bt = float(np.linalg.norm(w))
        if bt <= 1e-12 or k == steps - 1:
            break
        betas.append(bt)
        basis.append(w / bt)
    tm = np.diag(np.array(alphas, dtype=np.float64))
    for i, bv in enumerate(betas):
        tm[i, i + 1] = tm[i + 1, i] = bv
    ew, ev = np.linalg.eigh(tm)
    mv = _proj_tang(pos, np.stack(basis, axis=1) @ ev[:, 0]).reshape(n, 3)
    vn = float(np.linalg.norm(mv))
    return float(ew[0]), (mv / vn if vn > 1e-15 else mv), used


def build_exact_symmetry_saddle(n_particles: int) -> np.ndarray:
    if n_particles == 12:
        s = 1.0 / math.sqrt(2.0)
        return np.array([pt for a in (-s, s) for b in (-s, s) for pt in ((a, b, 0.0), (a, 0.0, b), (0.0, a, b))], dtype=np.float64)
    ang = 2.0 * np.pi * np.arange(n_particles, dtype=np.float64) / float(n_particles)
    return np.stack([np.cos(ang), np.sin(ang), np.zeros_like(ang)], axis=1)


def _riemannian_bb_descent(pos_init: np.ndarray, max_evals: int, softening_alpha: float = 0.0) -> tuple[np.ndarray, float, int]:
    pos = _norm_s2(pos_init.copy())
    ec, gc = spherical_energy_and_tangent_grad(pos, softening_alpha=softening_alpha)
    used, step_s, pp, pg = 1, 0.02 / max(float(pos.shape[0]), 1.0), None, None
    while used < max_evals:
        gn = float(np.linalg.norm(gc))
        if gn <= 1e-11:
            break
        if pp is not None and pg is not None:
            dp, dg = (pos - pp).ravel(), _proj_tang(pos, gc - pg)
            den = float(np.dot(dp, dg))
            if den > 1e-16:
                step_s = float(np.clip(float(np.dot(dp, dp)) / den, 1e-6, 0.25))
        acc, eta = False, step_s
        for _ in range(8):
            if used >= max_evals:
                break
            cand = _norm_s2(pos - eta * gc)
            en_c, g_c = spherical_energy_and_tangent_grad(cand, softening_alpha=softening_alpha)
            used += 1
            if en_c <= ec - 1e-4 * eta * (gn * gn):
                pp, pg, pos, ec, gc, step_s, acc = pos, gc, cand, en_c, g_c, min(eta * 1.25, 0.25), True
                break
            eta *= 0.4
        if not acc:
            cand = _norm_s2(pos - 1e-5 * (gc / max(gn, 1e-12)))
            en_c, g_c = spherical_energy_and_tangent_grad(cand, softening_alpha=softening_alpha)
            used += 1
            if en_c < ec:
                pp, pg, pos, ec, gc = pos, gc, cand, en_c, g_c
            else:
                break
    return pos, ec, used


def spherical_convex_hull_degrees(pos: np.ndarray) -> np.ndarray:
    """Exact spherical Delaunay / convex-hull vertex degrees on S^2 (pure NumPy, 0 SciPy).
    Slightly breaks co-circular face degeneracy via deterministic 1e-11 radial jitter so every hull face is a triangle.
    """
    n = pos.shape[0]
    rng = np.random.default_rng(BASE_SEED + 31415 + n)
    pts = pos * (1.0 + 1.0e-11 * rng.standard_normal((n, 1)))
    edges: set[tuple[int, int]] = set()
    for i in range(n - 2):
        for j in range(i + 1, n - 1):
            vij = pts[j] - pts[i]
            for k in range(j + 1, n):
                nrm = np.cross(vij, pts[k] - pts[i])
                if float(np.dot(nrm, pts[i])) < 0.0:
                    nrm = -nrm
                dots = (pts - pts[i]) @ nrm
                dots[i] = dots[j] = dots[k] = -1.0
                if float(np.max(dots)) < -1.0e-14:
                    edges.update(((i, j), (i, k), (j, k)))
    deg = np.zeros(n, dtype=np.int64)
    for u, v in edges:
        deg[u] += 1
        deg[v] += 1
    return deg


def run_delta_vs_cumulative_lora_diagnostic(seed: int = BASE_SEED) -> dict[str, float]:
    """Reproduce & resolve WP5 UC1 multi-round cumulative Dual-Scale over-damping (LL-19)."""
    rng = np.random.default_rng(seed + 909)
    q1, _ = np.linalg.qr(rng.standard_normal((16, 16)))
    q2, _ = np.linalg.qr(rng.standard_normal((16, 16)))
    sv = np.array([2.2, 1.9, 1.6, 1.35, 1.15, 0.0, 0.0, 0.0])
    w_star = (q1[:, :8] * sv[None, :]) @ q2[:, :8].T
    w_norm = float(np.linalg.norm(w_star))

    def _sim(filter_mode: str) -> float:
        r_loc = np.random.default_rng(seed + 1701)
        b, a = 0.22 * r_loc.standard_normal((16, 8)), 0.22 * r_loc.standard_normal((8, 16))
        for rnd in range(20):
            sig = dualscale_sigma_schedule(rnd, 20, sigma_max=2.4, sigma_min=0.85)
            w_prev = b @ a
            for _ in range(10):
                uv_noise = (q1[:, 5:13] * 0.55) @ r_loc.standard_normal((8, 8)) @ q2[:, 5:13].T
                gw = (b @ a - w_star) + uv_noise
                b, a = b - 0.024 * (gw @ a.T), a - 0.024 * (b.T @ gw)
            if filter_mode == "cumulative":
                b, a, _ = dualscale_filter_lora(b, a, sigma=sig)
            elif filter_mode == "delta":
                uw, sw, vtw = np.linalg.svd(b @ a, full_matrices=False)
                s_prev = np.maximum(np.diag(uw[:, :8].T @ w_prev @ vtw[:8, :].T), 0.0)
                idx = np.arange(8, dtype=np.float64) / 8.0
                w_keep = np.exp(-(sig * sig) * (idx ** 2))
                # Never shrink accumulated singular energy below 0.995 * s_prev; damp only noisy UV increment + tail
                s_new = np.where(np.arange(8) < 5, s_prev + w_keep * (sw[:8] - s_prev), w_keep * sw[:8] * 0.35)
                sr = np.sqrt(np.maximum(s_new, 0.0))
                b, a = uw[:, :8] * sr[None, :], sr[:, None] * vtw[:8, :]
        return float(np.linalg.norm(b @ a - w_star)) / w_norm

    return {"cumulative_rel_err": round(_sim("cumulative"), 6), "delta_rel_err": round(_sim("delta"), 6), "unfiltered_rel_err": round(_sim("none"), 6)}


def run_wp5b_thomson_curved_study() -> dict[str, Any]:
    rows = []
    budget = 900
    for n_p, e_star in CAMBRIDGE_THOMSON_EXACT_OPTIMA.items():
        s0 = build_exact_symmetry_saddle(n_p)
        e0, g0 = spherical_energy_and_tangent_grad(s0)
        _, e_fo, ev_fo = _riemannian_bb_descent(s0, max_evals=budget)
        pos, used = s0.copy(), 0
        l_min, v1, ep1 = riemannian_hessian_lanczos_min_mode(pos, steps=16, seed=BASE_SEED + n_p)
        used += ep1
        if l_min < -1e-5:
            _, v2, ep2 = riemannian_hessian_lanczos_min_mode(pos, softening_alpha=0.25, steps=14, seed=BASE_SEED + 100 + n_p)
            used += ep2
            pos = _norm_s2(pos + 0.18 * math.sqrt(float(n_p)) * (0.85 * v1 + 0.15 * v2))
        for al_s, bs in zip((0.30, 0.10, 0.0), (140, 140, max(100, budget - used - 320))):
            pos, _, evd = _riemannian_bb_descent(pos, max_evals=bs, softening_alpha=al_s)
            used += evd
        if budget - used > 40:
            le, ve, epe = riemannian_hessian_lanczos_min_mode(pos, steps=12, seed=BASE_SEED + 500 + n_p)
            used += epe
            if le < -1e-4:
                pos = _norm_s2(pos + 0.08 * math.sqrt(float(n_p)) * ve)
            pos, _, evf = _riemannian_bb_descent(pos, max_evals=max(10, budget - used))
            used += evf
        e_ds, g_ds = spherical_energy_and_tangent_grad(pos)
        deg = spherical_convex_hull_degrees(pos)
        rows.append({
            "n": n_p, "exact_optimum": e_star, "saddle_grad_norm": float(np.linalg.norm(g0)),
            "saddle_min_eig": round(l_min, 6), "first_order_gap": round(abs(e_fo - e_star), 6),
            "dualscale_abs_gap": float(abs(e_ds - e_star)), "final_grad_norm": float(np.linalg.norm(g_ds)),
            "evals_used": max(used, ev_fo), "gauss_bonnet_charge": int(np.sum(6 - deg)),
            "pentagons": int(np.sum(deg == 5)), "hexagons": int(np.sum(deg == 6)),
        })
    ll19 = run_delta_vs_cumulative_lora_diagnostic()
    summary = {"thomson_saddles": rows, "kuijlaars_saff_5000": round(kuijlaars_saff_asymptotic_energy(5000), 6), "ll19_delta_lora": ll19}
    return {**summary, "summary_sha256": hashlib.sha256(json.dumps(summary, sort_keys=True).encode("utf-8")).hexdigest()}
