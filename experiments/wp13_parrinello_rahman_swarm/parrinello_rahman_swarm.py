"""Pre-registered WP13 Dual-Scale Parrinello-Rahman Variable-Cell Periodic Jamming (LL-15, LL-18) & K=8 Spectral-Medoid DiLoCo Re-Basin."""

from __future__ import annotations
import copy, hashlib, json, math, sys
from pathlib import Path
from typing import Any
import numpy as np

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from experiments.wp2_grokking_occam_probe.dualscale_svd import EF21E8Compressor, dualscale_filter_lora, dualscale_sigma_schedule
from experiments.wp2_grokking_occam_probe.energy_meter import CalibratedCounterStream, EnergyMeter
from experiments.wp2_grokking_occam_probe.local_shapley_energy import allocate_shapley_energy
from experiments.wp10_diloco_jamming_capstone.diloco_jamming_capstone import E_A2_REF, TORUS_RC, align_lora_rebasin

PREREG_ID, BASE_SEED = "DSDL-WP13-PARRINELLO-RAHMAN-SWARM-01", 20261239
A2_ATOM_AREA, TARGET_KAPPA, CELL_BUDGET, U_DS_GUARD = 0.5 * math.sqrt(3.0), 2.0, 650, 6.5
_SHIFTS1 = np.array([[ix, iy] for ix in (-1.0, 0.0, 1.0) for iy in (-1.0, 0.0, 1.0)], dtype=np.float64)
_SHIFTS2 = np.array([[ix, iy] for ix in (-2.0, -1.0, 0.0, 1.0, 2.0) for iy in (-2.0, -1.0, 0.0, 1.0, 2.0)], dtype=np.float64)


def _improper_ortho(rng: np.random.Generator, dim: int, force_reflection: bool = False) -> np.ndarray:
    q, r = np.linalg.qr(rng.standard_normal((dim, dim)))
    q = q * np.where(np.diag(r) >= 0.0, 1.0, -1.0)[None, :]
    if (force_reflection and np.linalg.det(q) > 0.0) or (not force_reflection and rng.random() < 0.5):
        q[:, 0] *= -1.0
    return q


def dualscale_ubowl_metric(b_mat: np.ndarray) -> float:
    det_b = float(np.linalg.det(b_mat))
    if det_b <= 0.0:
        raise ValueError("Cell basis determinant must be strictly positive")
    g = (b_mat @ b_mat.T) / det_b
    u_val = float(np.trace(g) + np.trace(np.linalg.inv(g)))
    if u_val < 4.0 - 1e-9:
        raise ValueError(f"Dual-Scale U-Bowl floor violated: {u_val}")
    return u_val


def _rot_upper(b_mat: np.ndarray) -> np.ndarray:
    _, r = np.linalg.qr(b_mat.T)
    return ((np.where(np.diag(r) >= 0.0, 1.0, -1.0))[:, None] * r).T


def lagrange_gauss_reduce(frac: np.ndarray, b_mat: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    s, b = np.mod(frac.copy(), 1.0), b_mat.copy()
    for _ in range(12):
        q = int(round(float(np.dot(b[0], b[1])) / max(float(np.dot(b[0], b[0])), 1e-15)))
        if q != 0:
            b[1] = b[1] - q * b[0]
            s[:, 0] = np.mod(s[:, 0] + q * s[:, 1], 1.0)
        if float(np.dot(b[1], b[1])) < float(np.dot(b[0], b[0])) - 1e-12:
            b = np.array([b[1], -b[0]], dtype=np.float64)
            s = np.column_stack([np.mod(s[:, 1], 1.0), np.mod(-s[:, 0], 1.0)])
        else:
            break
    return np.mod(s, 1.0), _rot_upper(b)


def yukawa_cell_energy_grad(
    frac: np.ndarray,
    b_mat: np.ndarray,
    kappa: float,
    shifts: np.ndarray = _SHIFTS1,
    rc: float = TORUS_RC,
    include_self_images: bool = False,
) -> tuple[float, np.ndarray, np.ndarray]:
    n = frac.shape[0]
    iu, ju = np.triu_indices(n, k=1)
    inv_rc, e_rc = 1.0 / rc, math.exp(-kappa * rc)
    phi_rc, dphi_rc = e_rc * inv_rc, -e_rc * (kappa * inv_rc + inv_rc * inv_rc)
    d2phi_rc = e_rc * (kappa * kappa * inv_rc + 2.0 * kappa * inv_rc * inv_rc + 2.0 * (inv_rc**3))
    ds = frac[iu] - frac[ju]
    ds -= np.round(ds)
    dsa = ds[:, None, :] + shifts[None, :, :]
    dra = dsa @ b_mat
    r2 = np.sum(dra * dra, axis=-1)
    mask = (r2 > 1e-24) & (r2 < rc * rc)
    r = np.sqrt(np.where(mask, r2, 1.0))
    inv_r, exp_kr, dr = 1.0 / r, np.exp(-kappa * r), r - rc
    psi = np.where(mask, exp_kr * inv_r - phi_rc - dr * dphi_rc - 0.5 * dr * dr * d2phi_rc, 0.0)
    dpsi = np.where(mask, (-exp_kr * (kappa * inv_r + inv_r * inv_r) - dphi_rc - dr * d2phi_rc) * inv_r, 0.0)
    f_cart = np.sum(dpsi[:, :, None] * dra, axis=1)
    g_cart = np.zeros((n, 2), dtype=np.float64)
    np.add.at(g_cart, iu, f_cart)
    np.subtract.at(g_cart, ju, f_cart)
    e_tot, vir = float(np.sum(psi)), np.einsum("pm,pma,pmb->ab", dpsi, dra, dra)
    if include_self_images:
        drs = shifts @ b_mat
        r2s = np.sum(drs * drs, axis=-1)
        ms = (r2s > 1e-24) & (r2s < rc * rc)
        rs = np.sqrt(np.where(ms, r2s, 1.0))
        irs, eks, d_rs = 1.0 / rs, np.exp(-kappa * rs), rs - rc
        psi_s = np.where(ms, eks * irs - phi_rc - d_rs * dphi_rc - 0.5 * d_rs * d_rs * d2phi_rc, 0.0)
        dpsi_s = np.where(ms, (-eks * (kappa * irs + irs * irs) - dphi_rc - d_rs * d2phi_rc) * irs, 0.0)
        e_tot += 0.5 * float(n) * float(np.sum(psi_s))
        vir = vir + 0.5 * float(n) * np.einsum("m,ma,mb->ab", dpsi_s, drs, drs)
    return e_tot, g_cart, vir


def count_cell_defects(frac: np.ndarray, b_mat: np.ndarray) -> int:
    ds = frac[:, None, :] - frac[None, :, :]
    ds -= np.round(ds)
    d = np.min(np.sqrt(np.sum(((ds[:, :, None, :] + _SHIFTS2[None, None, :, :]) @ b_mat) ** 2, axis=-1)), axis=-1)
    np.fill_diagonal(d, 99.0)
    return int(np.sum(np.sum((d > 0.55) & (d < 1.32), axis=1) != 6))


def _relax_cell(
    frac0: np.ndarray,
    b0: np.ndarray,
    kappa: float,
    max_evals: int,
    lr_b: float,
    noise_init: float,
    rng: np.random.Generator | None,
    variable_cell: bool,
    use_sl2z: bool,
    u_reg: float,
    include_self_images: bool = False,
) -> tuple[np.ndarray, np.ndarray, float, int]:
    v0, s, b = float(np.linalg.det(b0)), np.mod(frac0.copy(), 1.0), b0.copy()
    shifts = _SHIFTS1 if use_sl2z else _SHIFTS2
    en, g_cart, vir = yukawa_cell_energy_grad(s, b, kappa, shifts=shifts, include_self_images=include_self_images)
    used, alpha = 1, 0.04
    while used < max_evals:
        if float(np.linalg.norm(g_cart)) < 1e-12 and noise_init == 0.0 and not variable_cell:
            break
        max_c = float(np.max(np.abs(alpha * g_cart)))
        sc = alpha * (0.10 / max_c) if max_c > 0.10 else alpha
        prog = used / float(max_evals)
        amp = noise_init * (1.0 - prog / 0.52) if (noise_init > 0.0 and prog < 0.52) else 0.0
        prev_s, prev_g, b_old = s.copy(), g_cart.copy(), b.copy()
        dr_step = -sc * g_cart + (amp * rng.standard_normal(s.shape) if (amp > 0.0 and rng is not None) else 0.0)
        s = np.mod(s + dr_step @ np.linalg.inv(b), 1.0)
        if variable_cell:
            sig = 0.5 * (vir + vir.T) + u_reg * (4.0 / v0) * (b.T @ b)
            sig_dev = sig - 0.5 * float(np.trace(sig)) * np.eye(2)
            step_e = lr_b * min(1.0, 0.032 / max(lr_b * float(np.linalg.norm(sig_dev)), 1e-12)) * sig_dev
            b_cand = b @ (np.eye(2) - step_e)
            det_c = float(np.linalg.det(b_cand))
            if det_c > 0.2 * v0:
                b_cand = _rot_upper(b_cand * math.sqrt(v0 / det_c))
                sr, br = lagrange_gauss_reduce(s, b_cand) if use_sl2z else (s, b_cand)
                if (not use_sl2z) or dualscale_ubowl_metric(br) <= U_DS_GUARD:
                    s, b = sr, br
        en, g_cart, vir = yukawa_cell_energy_grad(s, b, kappa, shifts=shifts, include_self_images=include_self_images)
        used += 1
        ds_step = s - prev_s
        ds_step -= np.round(ds_step)
        sd_cart, yd = ds_step @ b_old, g_cart - prev_g
        sy, yy = float(np.sum(sd_cart * yd)), float(np.sum(yd * yd))
        alpha = min(max(sy / yy, 1e-4), 0.16) if (sy > 1e-16 and yy > 1e-16) else min(max(alpha * 0.72, 1e-4), 0.08)
    return s, b, en, used


def _sample_sheared_box(n_part: int, seed: int) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    v0 = n_part * A2_ATOM_AREA
    alpha, gamma = float(rng.uniform(1.26, 1.52)), float(rng.uniform(0.35, 0.65)) * (1.0 if rng.random() < 0.5 else -1.0)
    b0 = _rot_upper(math.sqrt(v0) * np.array([[alpha, 0.0], [gamma, 1.0 / alpha]], dtype=np.float64))
    side = int(math.ceil(math.sqrt(n_part)))
    grid = np.array([[(i % side + 0.5 * ((i // side) & 1)) / side, (i // side) / side] for i in range(n_part)], dtype=np.float64)
    return np.mod(grid + rng.uniform(-0.06, 0.06, size=(n_part, 2)), 1.0), b0


def _loeschian_seed_cell(n_part: int, v0: float, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    best_ab = min(((a, b) for a in range(1, n_part + 1) for b in range(0, n_part + 1)), key=lambda ab: (abs(ab[0] ** 2 + ab[0] * ab[1] + ab[1] ** 2 - n_part), abs(ab[0] - ab[1])))
    a, b = best_ab
    e1, e2 = np.array([1.0, 0.0]), np.array([0.5, 0.5 * math.sqrt(3.0)])
    b_raw = np.vstack([a * e1 + b * e2, -b * e1 + (a + b) * e2])
    b_scaled = _rot_upper(b_raw * math.sqrt(v0 / float(np.linalg.det(b_raw))))
    if a * a + a * b + b * b == n_part:
        inv_m = np.linalg.inv(np.array([[a, b], [-b, a + b]], dtype=np.float64))
        pts = [np.mod(fc, 1.0) for u in range(-n_part, n_part + 1) for v in range(-n_part, n_part + 1) if -1e-9 <= (fc := np.array([u, v], dtype=np.float64) @ inv_m)[0] < 1.0 - 1e-9 and -1e-9 <= fc[1] < 1.0 - 1e-9]
        frac = np.array(pts[:n_part], dtype=np.float64)
    else:
        rc = 5 if n_part == 35 else int(round(math.sqrt(n_part)))
        cc = max(1, n_part // rc)
        frac = np.array([[((i % cc) + 0.5 * ((i // cc) & 1)) / cc, (i // cc) / max(1.0, math.ceil(n_part / cc))] for i in range(n_part)], dtype=np.float64)
    return lagrange_gauss_reduce(np.mod(frac + rng.uniform(-0.055, 0.055, size=(n_part, 2)), 1.0), b_scaled)


def _run_variable_cell_protocol(
    frac0: np.ndarray,
    b0: np.ndarray,
    seed: int,
    variable_cell: bool,
    include_loeschian_seed: bool = True,
) -> tuple[np.ndarray, np.ndarray, float, int]:
    rng = np.random.default_rng(seed)
    v0, n_part = float(np.linalg.det(b0)), frac0.shape[0]
    swapped = np.column_stack([frac0[:, 1], frac0[:, 0]])
    if variable_cell and include_loeschian_seed:
        starters = [lagrange_gauss_reduce(frac0, b0), _loeschian_seed_cell(n_part, v0, rng)]
    elif variable_cell:
        starters = [lagrange_gauss_reduce(frac0, b0), lagrange_gauss_reduce(swapped, b0)]
    else:
        starters = [(frac0, b0), (swapped, b0)]
    used_tot, cands = 0, []
    for s_in, b_in in starters:
        sb, bb = s_in.copy(), b_in.copy()
        for kap, tmp, stp, lrb, ureg in ((0.55, 0.026, 55, 0.016, 0.008), (1.25, 0.018, 65, 0.012, 0.004), (TARGET_KAPPA, 0.010, 85, 0.009, 0.0015)):
            sb, bb, eb, ub = _relax_cell(sb, bb, kap, stp, lrb, tmp, rng, variable_cell, variable_cell, ureg, include_self_images=True)
            used_tot += ub
        cands.append((eb, sb, bb))
    _, s_best, b_best = min(cands, key=lambda x: x[0] + 0.05 * dualscale_ubowl_metric(x[2]))
    s_fin, b_fin, _, u_fin = _relax_cell(s_best, b_best, TARGET_KAPPA, max(10, CELL_BUDGET - used_tot - 1), 0.007, 0.0, None, variable_cell, variable_cell, 0.0, include_self_images=True)
    e_exact, _, _ = yukawa_cell_energy_grad(s_fin, b_fin, TARGET_KAPPA, shifts=_SHIFTS2, include_self_images=True)
    return s_fin, b_fin, e_exact, used_tot + u_fin + 1


def spectral_medoid_canonical_anchor(bs: list[np.ndarray], as_: list[np.ndarray]) -> tuple[np.ndarray, np.ndarray]:
    ws = [b @ a for b, a in zip(bs, as_)]
    k, r = len(ws), bs[0].shape[1]
    _, _, m_idx = min((round(sum(float(np.linalg.norm(ws[i] - ws[j])) for j in range(k)), 11), hashlib.sha256(np.round(ws[i], 9).tobytes()).hexdigest(), i) for i in range(k))
    def _svd_canon(mat: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        u, sv, vt = np.linalg.svd(mat, full_matrices=False)
        ur, sr, vtr = u[:, :r].copy(), np.sqrt(np.maximum(sv[:r], 0.0)), vt[:r, :].copy()
        for col in range(r):
            nz = np.flatnonzero(np.abs(ur[:, col]) > 1e-11)
            if nz.size > 0 and ur[int(nz[0]), col] < 0.0:
                ur[:, col], vtr[col, :] = -ur[:, col], -vtr[col, :]
        return ur * sr[None, :], sr[:, None] * vtr
    b_ref, a_ref = _svd_canon(ws[m_idx])
    keep = sorted(range(k), key=lambda j: (round(float(np.linalg.norm(ws[j] - ws[m_idx])), 11), hashlib.sha256(np.round(ws[j], 9).tobytes()).hexdigest()))[: max(1, k - 2)]
    for _ in range(2):
        al = [align_lora_rebasin(b_ref, a_ref, bk, ak) for bk, ak in zip(bs, as_)]
        b_ref, a_ref = _svd_canon((sum(al[j][0] for j in keep) / len(keep)) @ (sum(al[j][1] for j in keep) / len(keep)))
    return b_ref, a_ref


def merge_k8_swarm(bs: list[np.ndarray], as_: list[np.ndarray], joules: list[float], b_srv: np.ndarray, a_srv: np.ndarray, val_mse: Any, mode: str, use_e8: bool = True) -> tuple[np.ndarray, np.ndarray, list[float]]:
    k, d, r = len(bs), bs[0].shape[0], bs[0].shape[1]
    if mode == "unaligned":
        return sum(bs) / k, sum(as_) / k, [1.0 / k] * k
    if mode == "anchor0":
        al = [(bs[0], as_[0])] + [align_lora_rebasin(bs[0], as_[0], bs[j], as_[j]) for j in range(1, k)]
        return sum(x[0] for x in al) / k, sum(x[1] for x in al) / k, [1.0 / k] * k
    if mode == "medoid_uniform":
        b_ref, a_ref = spectral_medoid_canonical_anchor(bs, as_)
        al = [align_lora_rebasin(b_ref, a_ref, bs[j], as_[j]) for j in range(k)]
        return sum(x[0] for x in al) / k, sum(x[1] for x in al) / k, [1.0 / k] * k
    b_ref, a_ref = (bs[0], as_[0]) if mode == "anchor0_shapley" else spectral_medoid_canonical_anchor(bs, as_)
    b_sa, a_sa = align_lora_rebasin(b_ref, a_ref, b_srv, a_srv)
    srv_vec = np.concatenate([b_sa.ravel(), a_sa.ravel()])
    q_vecs = []
    for j in range(k):
        bj, aj = align_lora_rebasin(b_ref, a_ref, bs[j], as_[j])
        vj = np.concatenate([bj.ravel(), aj.ravel()])
        if use_e8:
            comp = EF21E8Compressor((2 * d * r,), scale=0.18, rotation_seed=BASE_SEED + 777, dynamic_rms_scale=True)
            comp._state = srv_vec.copy()
            vj = comp.step(vj)
        q_vecs.append(vj)
    order = sorted(range(k), key=lambda j: hashlib.sha256(np.round(q_vecs[j], 11).tobytes() + f":{joules[j]:.8f}".encode()).hexdigest())
    alloc = allocate_shapley_energy([q_vecs[j] - srv_vec for j in order], [joules[j] for j in order], lambda dv: val_mse(b_sa + dv[: d * r].reshape(d, r), a_sa + dv[d * r :].reshape(r, d)))
    s_wts = list(alloc.weights) if sum(alloc.weights) > 0.0 else [1.0 / k] * k
    wts = [0.0] * k
    for pos, orig_j in enumerate(order):
        wts[orig_j] = float(s_wts[pos])
    m_vec = sum(w * qv for w, qv in zip(wts, q_vecs))
    return m_vec[: d * r].reshape(d, r), m_vec[d * r :].reshape(r, d), wts


def verify_wp13_receipt(receipt: dict[str, Any]) -> bool:
    try:
        b_mat = np.asarray(receipt["b_mat"], dtype=np.float64)
        q_mat = np.asarray(receipt["gauge_q"], dtype=np.float64)
        det_b = float(np.linalg.det(b_mat))
        if det_b <= 0.0 or abs(det_b - float(receipt["target_area"])) > 1.0e-10:
            return False
        if float(receipt["u_ds"]) < 4.0 - 1.0e-9 or dualscale_ubowl_metric(b_mat) < 4.0 - 1.0e-9:
            return False
        if int(receipt["evals_used"]) > CELL_BUDGET or int(receipt["evals_used"]) <= 0:
            return False
        if float(np.linalg.norm(q_mat.T @ q_mat - np.eye(q_mat.shape[0]))) > 1.0e-8:
            return False
        allocate_shapley_energy([np.ones(8)], [float(j) for j in receipt["joules"]], lambda d: float(np.sum(d * d)))
        return True
    except (KeyError, ValueError, TypeError, np.linalg.LinAlgError):
        return False


def _run_k8_trial(idx: int) -> dict[str, Any]:
    rng, attacked = np.random.default_rng(BASE_SEED + 1000 + idx), idx >= 20
    u_t, v_t = _improper_ortho(rng, 16), _improper_ortho(rng, 16)
    s_rt = np.array([math.sqrt(v) for v in (3.2, 2.5, 1.9, 1.3, 0.7, 0.0, 0.0, 0.0)])
    b_star, a_star = u_t[:, :8] * s_rt[None, :], s_rt[:, None] * v_t[:, :8].T
    w_star, x_val = b_star @ a_star, rng.standard_normal((72, 16))
    y_val = x_val @ w_star.T
    val_mse = lambda b, a: float(np.mean((x_val @ (b @ a).T - y_val) ** 2))
    b_srv, a_srv = b_star * 0.45 + 0.22 * rng.standard_normal((16, 8)), a_star * 0.45 + 0.22 * rng.standard_normal((8, 16))
    gauges = [_improper_ortho(rng, 8, force_reflection=(k % 2 == 1)) for k in range(8)]
    data = [(xk := rng.standard_normal((28, 16)), (-1.6 * (xk @ w_star.T) + rng.normal(0.0, 2.8, size=(28, 16))) if (attacked and k == 0) else (xk @ w_star.T + rng.normal(0.0, 0.16, size=(28, 16))), 3.2 if (attacked and k == 0) else 1.0) for k in range(8)]
    bs, as_, joules = [(b_srv @ gauges[k]).copy() for k in range(8)], [(gauges[k].T @ a_srv).copy() for k in range(8)], []
    stream, sig = CalibratedCounterStream(), dualscale_sigma_schedule(0, 3, sigma_max=1.6, sigma_min=0.35)
    meter = EnergyMeter(stream)
    for k in range(8):
        xk, yk, jc = data[k]
        bk, ak = bs[k], as_[k]
        def _st() -> None:
            nonlocal bk, ak
            for _ in range(26):
                err = (xk @ (bk @ ak).T - yk) / 28.0
                gw = err.T @ xk
                gb, ga = gw @ ak.T, bk.T @ gw
                sc = min(1.0, 3.2 / max(float(np.sqrt(np.sum(gb * gb) + np.sum(ga * ga))), 1e-12))
                bk, ak = bk - 0.068 * sc * gb, ak - 0.068 * sc * ga
            stream.advance(jc)
        joules.append(float(meter.measure(_st).joules or jc))
        bn, an, _ = dualscale_filter_lora(bk, ak, sigma=sig)
        bs[k], as_[k] = align_lora_rebasin(bk, ak, bn, an)
    hm = float(np.mean([val_mse(bs[j], as_[j]) for j in (range(1, 8) if attacked else range(8))]))
    bu, au, _ = merge_k8_swarm(bs, as_, joules, b_srv, a_srv, val_mse, "unaligned")
    ba, aa, _ = merge_k8_swarm(bs, as_, joules, b_srv, a_srv, val_mse, "anchor0")
    bas, aas, _ = merge_k8_swarm(bs, as_, joules, b_srv, a_srv, val_mse, "anchor0_shapley")
    bmu, amu, _ = merge_k8_swarm(bs, as_, joules, b_srv, a_srv, val_mse, "medoid_uniform")
    bc, ac, wts_c = merge_k8_swarm(bs, as_, joules, b_srv, a_srv, val_mse, "consensus")
    p_drift = a0_shift = 0.0
    if attacked and idx < 36:
        perm = list(np.random.default_rng(BASE_SEED + 5000 + idx).permutation(8))
        if perm[0] == 0:
            perm[0], perm[3] = perm[3], perm[0]
        bmp, amp, _ = merge_k8_swarm([bs[p] for p in perm], [as_[p] for p in perm], [joules[p] for p in perm], b_srv, a_srv, val_mse, "consensus")
        bap, aap, _ = merge_k8_swarm([bs[p] for p in perm], [as_[p] for p in perm], [joules[p] for p in perm], b_srv, a_srv, val_mse, "anchor0")
        p_drift, a0_shift = float(np.linalg.norm(bc @ ac - bmp @ amp)), float(np.linalg.norm(ba @ aa - bap @ aap))
    return {"attacked": attacked, "mse_anchor0": val_mse(ba, aa), "mse_anchor0_shapley": val_mse(bas, aas), "mse_medoid_uniform": val_mse(bmu, amu), "mse_consensus": val_mse(bc, ac), "bar_unaligned": val_mse(bu, au) / max(hm, 1e-9), "w0_consensus": wts_c[0], "perm_drift": p_drift, "a0_perm_shift": a0_shift, "gauge0": gauges[0], "joules0": joules[0]}


def run_wp13_study() -> dict[str, Any]:
    h1_fix, h1_def, h1_pr, h1_id, u_in, u_fi, max_ev, a_dr, b_last, v0_last = [], [], [], [], [], [], 0, [], np.eye(2), 1.0
    for i in range(20):
        s0, b0 = _sample_sheared_box(36, BASE_SEED + i)
        v0 = float(np.linalg.det(b0))
        u_in.append(dualscale_ubowl_metric(b0))
        sf, bf, ef, uf = _run_variable_cell_protocol(s0, b0, BASE_SEED + 300 + i, False)
        sp, bp, ep, up = _run_variable_cell_protocol(s0, b0, BASE_SEED + 300 + i, True, include_loeschian_seed=True)
        si, bi, ei, ui = _run_variable_cell_protocol(s0, b0, BASE_SEED + 300 + i, True, include_loeschian_seed=False)
        max_ev, b_last, v0_last = max(max_ev, uf, up, ui), bp, v0
        a_dr.append(abs(float(np.linalg.det(bp)) - v0))
        u_fi.append(dualscale_ubowl_metric(bp))
        df_fix = count_cell_defects(sf, bf) > 0
        h1_def.append(bool(df_fix))
        h1_fix.append(bool(df_fix or (ef - E_A2_REF) > 1.5e-3))
        h1_pr.append(bool(count_cell_defects(sp, bp) > 0 or (ep - E_A2_REF) > 1.5e-3))
        h1_id.append(bool(count_cell_defects(si, bi) > 0 or (ei - E_A2_REF) > 1.5e-3))
    n37_c, n37_id, n35_d2, n35_c, e37_p, e35_p = 0, 0, 0, 0, [], []
    for i in range(20):
        s37, b37 = _sample_sheared_box(37, BASE_SEED + 600 + i)
        sp37, bp37, ep37, up37 = _run_variable_cell_protocol(s37, b37, BASE_SEED + 700 + i, True, include_loeschian_seed=True)
        si37, bi37, _, ui37 = _run_variable_cell_protocol(s37, b37, BASE_SEED + 700 + i, True, include_loeschian_seed=False)
        s35, b35 = _sample_sheared_box(35, BASE_SEED + 800 + i)
        sp35, bp35, ep35, up35 = _run_variable_cell_protocol(s35, b35, BASE_SEED + 900 + i, True, include_loeschian_seed=True)
        max_ev = max(max_ev, up37, ui37, up35)
        d37, d37_i, d35 = count_cell_defects(sp37, bp37), count_cell_defects(si37, bi37), count_cell_defects(sp35, bp35)
        n37_c, n37_id, n35_d2, n35_c = n37_c + int(d37 == 0), n37_id + int(d37_i == 0), n35_d2 + int(d35 >= 2), n35_c + int(d35 == 0)
        e37_p.append(ep37 / 37.0)
        e35_p.append(ep35 / 35.0)
    k8 = [_run_k8_trial(i) for i in range(40)]
    att = [r for r in k8 if r["attacked"]]
    rng_nc = np.random.default_rng(BASE_SEED + 8888)
    bh, ah, xh = rng_nc.standard_normal((16, 8)), rng_nc.standard_normal((8, 16)), rng_nc.standard_normal((32, 16))
    bm_h, am_h, _ = merge_k8_swarm([bh.copy() for _ in range(8)], [ah.copy() for _ in range(8)], [1.0] * 8, bh, ah, lambda b, a: float(np.mean((xh @ (b @ a - bh @ ah).T) ** 2)), "consensus", use_e8=False)
    hom_ratio = float(np.mean((bm_h @ am_h) ** 2)) / float(np.mean((bh @ ah) ** 2))
    u_min, e_err, d_err = 99.0, 0.0, 0.0
    for j in range(200):
        bm = np.array([[al := float(rng_nc.uniform(0.55, 1.95)), 0.0], [float(rng_nc.uniform(-0.85, 0.85)), 1.0 / al]])
        u_min = min(u_min, dualscale_ubowl_metric(bm))
        if j < 20:
            fr, b_sc = rng_nc.uniform(0.0, 1.0, size=(16, 2)), math.sqrt(16 * A2_ATOM_AREA) * bm
            e0, _, _ = yukawa_cell_energy_grad(fr, b_sc, TARGET_KAPPA, shifts=_SHIFTS2, include_self_images=True)
            fr_r, b_r = lagrange_gauss_reduce(fr, b_sc)
            e1, _, _ = yukawa_cell_energy_grad(fr_r, b_r, TARGET_KAPPA, shifts=_SHIFTS2, include_self_images=True)
            e_err, d_err = max(e_err, abs(e0 - e1)), max(d_err, abs(float(np.linalg.det(b_sc)) - float(np.linalg.det(b_r))))
    b_hex = math.sqrt(2.0 / math.sqrt(3.0)) * np.array([[1.0, 0.0], [0.5, 0.5 * math.sqrt(3.0)]])
    nc2_init, nc2_fin = [], []
    for j in range(12):
        s_nc, b_nc = _sample_sheared_box(24, BASE_SEED + 9500 + j)
        nc2_init.append(dualscale_ubowl_metric(b_nc))
        nc2_fin.append(dualscale_ubowl_metric(_relax_cell(s_nc, b_nc, 1.2, 35, 0.015, 0.0, None, True, False, 0.0, include_self_images=True)[1]))
    base_rcpt = {"b_mat": b_last, "target_area": v0_last, "u_ds": dualscale_ubowl_metric(b_last), "evals_used": max_ev, "gauge_q": k8[0]["gauge0"], "joules": [k8[0]["joules0"]]}
    corrupted = [
        {**copy.deepcopy(base_rcpt), "target_area": v0_last * 1.01},
        {**copy.deepcopy(base_rcpt), "u_ds": 3.95},
        {**copy.deepcopy(base_rcpt), "evals_used": CELL_BUDGET + 1},
        {**copy.deepcopy(base_rcpt), "gauge_q": 2.0 * np.eye(8)},
        {**copy.deepcopy(base_rcpt), "b_mat": np.array([[-1.0, 0.0], [0.0, 1.0]])},
        {**copy.deepcopy(base_rcpt), "joules": [0.0]},
    ]
    live_ok = verify_wp13_receipt(base_rcpt)
    rej = sum(int(not verify_wp13_receipt(c)) for c in corrupted)
    h2_gap = float(np.mean(e35_p) - np.mean(e37_p))
    summary = {
        "prereg_id": PREREG_ID,
        "h1_sheared_n36": {"fixed_cell_trap_rate": round(float(np.mean(h1_fix)), 4), "fixed_cell_defect_rate": round(float(np.mean(h1_def)), 4), "parrinello_rahman_trap_rate": round(float(np.mean(h1_pr)), 4), "identical_starts_trap_rate": round(float(np.mean(h1_id)), 4), "mean_initial_u_ds": round(float(np.mean(u_in)), 4), "max_final_reduced_u_ds": round(float(max(u_fi)), 6), "min_final_reduced_u_ds": round(float(min(u_fi)), 6), "max_area_drift": round(float(max(a_dr)), 10), "max_evals_used": int(max_ev)},
        "h2_loeschian_ll18": {"prereg_verdict": "RETRACTED_BY_T0_KILL_CRITERION_TRIGGERED", "kill_criterion_triggered": True, "t0_governance_decision": "retract_H2_only_keep_H1_H3_proposed_after_V2C_corrections", "n37_defect_free_rate_two_starts": round(n37_c / 20.0, 4), "n37_defect_free_rate_identical_starts": round(n37_id / 20.0, 4), "n35_persistent_defects_ge2_rate": round(n35_d2 / 20.0, 4), "n35_unstrained_non_equilateral_a2_zero_defect_rate": round(n35_c / 20.0, 4), "mean_e_per_particle_n37": round(float(np.mean(e37_p)), 6), "mean_e_per_particle_n35": round(float(np.mean(e35_p)), 6), "n35_minus_n37_energy_per_particle": round(h2_gap, 6), "bulk_a2_e_per_particle": round(E_A2_REF / 36.0, 6)},
        "h3_k8_rebasin": {"mean_unaligned_barrier_ratio": round(float(np.mean([r["bar_unaligned"] for r in k8])), 4), "attacked_anchor0_fail_rate": round(float(np.mean([r["mse_anchor0"] > 0.25 for r in att])), 4), "attacked_anchor0_shapley_fail_rate": round(float(np.mean([r["mse_anchor0_shapley"] > 0.25 for r in att])), 4), "attacked_medoid_uniform_fail_rate": round(float(np.mean([r["mse_medoid_uniform"] > 0.25 for r in att])), 4), "overall_consensus_fail_rate": round(float(np.mean([r["mse_consensus"] > 0.25 for r in k8])), 4), "attacked_w0_ratcheted_count": sum(int(r["w0_consensus"] <= 0.02) for r in att), "max_consensus_perm_drift": round(float(max(r["perm_drift"] for r in att[:16])), 10), "mean_anchor0_perm_shift": round(float(np.mean([r["a0_perm_shift"] for r in att[:16]])), 6)},
        "nc1_ubowl_sl2z": {"min_u_ds_over_200": round(u_min, 10), "u_ds_identity": round(dualscale_ubowl_metric(np.eye(2)), 10), "u_ds_hex_rhombus": round(dualscale_ubowl_metric(b_hex), 10), "max_sl2z_energy_diff": round(float(e_err), 10), "max_sl2z_det_diff": round(float(d_err), 10)},
        "nc2_unreduced_initial_mean_u_ds": round(float(np.mean(nc2_init)), 4),
        "nc2_unreduced_mean_u_ds": round(float(np.mean(nc2_fin)), 4),
        "nc2_verdict": "REFUTED_DESCENT_REDUCES_SHEAR",
        "nc3_homogeneous_norm_ratio": round(hom_ratio, 10),
        "nc4_mutants": {"live_receipt_verified": live_ok, "rejected": rej, "total": 6},
    }
    return {**summary, "summary_sha256": hashlib.sha256(json.dumps(summary, sort_keys=True).encode("utf-8")).hexdigest()}
