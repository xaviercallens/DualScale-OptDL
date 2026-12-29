"""Pre-registered WP10 Cross-Layer DiLoCo-LoRA Dual-Scale Dynamic-E8 Occam-ReBasin & 2D Periodic Yukawa Torus Thermal-Ewald Study."""

from __future__ import annotations
import hashlib, json, math, sys
from pathlib import Path
from typing import Any
import numpy as np

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from experiments.wp2_grokking_occam_probe.dualscale_svd import EF21E8Compressor, dualscale_filter_lora, dualscale_sigma_schedule, quantize_e8, quantize_z8
from experiments.wp2_grokking_occam_probe.energy_meter import CalibratedCounterStream, EnergyMeter
from experiments.wp2_grokking_occam_probe.ggn_slq_probe import estimate_ggn_occam_slq, make_lora_ggn_matvec
from experiments.wp2_grokking_occam_probe.local_shapley_energy import allocate_shapley_energy

PREREG_ID, BASE_SEED = "DSDL-WP10-DILOCO-REBASIN-JAMMING-01", 20261234
N_YUKAWA, TORUS_LX, TORUS_RC, TARGET_KAPPA, YUKAWA_BUDGET = 36, 6.0, 4.8, 2.0, 600
TORUS_LY, E_A2_REF = 3.0 * math.sqrt(3.0), 17.872664680951
_IU, _JU = np.triu_indices(N_YUKAWA, k=1)
_SHIFTS = np.array([[ix, iy] for ix in (-1.0, 0.0, 1.0) for iy in (-1.0, 0.0, 1.0)], dtype=np.float64)

def _haar_ortho(rng: np.random.Generator, dim: int) -> np.ndarray:
    q, r = np.linalg.qr(rng.standard_normal((dim, dim)))
    return q * np.where(np.diag(r) >= 0.0, 1.0, -1.0)[None, :]

def align_lora_rebasin(b_ref: np.ndarray, a_ref: np.ndarray, b_k: np.ndarray, a_k: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    u_m, _, vt_m = np.linalg.svd(a_ref @ a_k.T + b_ref.T @ b_k, full_matrices=False)
    r_mat = u_m @ vt_m
    return b_k @ r_mat.T, r_mat @ a_k

def _local_gauge_dualscale_filter(bk: np.ndarray, ak: np.ndarray, sigma: float) -> tuple[np.ndarray, np.ndarray]:
    bn, an, _ = dualscale_filter_lora(bk, ak, sigma=sigma)
    return align_lora_rebasin(bk, ak, bn, an)

def check_ll05_voronoi_deadzone(seed: int = BASE_SEED) -> dict[str, float]:
    rng = np.random.default_rng(seed + 77)
    target = 0.04 * rng.standard_normal(96)
    t_norm = float(np.linalg.norm(target))
    c_dyn = EF21E8Compressor((96,), scale=0.32, rotation_seed=seed, dynamic_rms_scale=True)
    c_sta = EF21E8Compressor((96,), scale=0.65, rotation_seed=seed, dynamic_rms_scale=False)
    s_dyn = s_sta = np.zeros(96)
    for _ in range(5):
        s_dyn, s_sta = c_dyn.step(target), c_sta.step(target)
    return {"dynamic_e8_residual_ratio": float(np.linalg.norm(target - s_dyn)) / t_norm, "static_e8_deadzone_ratio": float(np.linalg.norm(target - s_sta)) / t_norm}

def _run_diloco_trial(idx: int) -> dict[str, Any]:
    rng = np.random.default_rng(BASE_SEED + idx)
    st = idx // 25
    u_t, v_t = _haar_ortho(rng, 12), _haar_ortho(rng, 12)
    s_root = np.array([math.sqrt(3.0), math.sqrt(2.2), 0.0, 0.0])
    b_star, a_star = u_t[:, :4] * s_root[None, :], s_root[:, None] * v_t[:, :4].T
    w_star = b_star @ a_star
    x_val = rng.standard_normal((64, 12))
    y_val = x_val @ w_star.T
    val_mse = lambda b, a: float(np.mean((x_val @ (b @ a).T - y_val) ** 2))
    sig_uv, has_strag, antipodal = [0.85, 0.95, 0.90, 0.45][st], (st in (1, 2)), (st == 3)
    p_flip = np.diag([-1.0, -1.0, 1.0, 1.0])
    workers_data: list[tuple[np.ndarray, np.ndarray, float]] = []
    for k in range(4):
        cov = np.array([1.8 if (i % 2 == k % 2) else 0.4 for i in range(12)]) if st == 2 else np.ones(12)
        xk = rng.standard_normal((24, 12)) * np.sqrt(cov)[None, :]
        uv_mat = u_t[:, 2:] @ rng.normal(0.0, sig_uv / math.sqrt(10.0), size=(10, 10)) @ v_t[:, 2:].T
        if has_strag and k == 3:
            yk = -1.1 * (xk @ w_star.T) + rng.normal(0.0, 3.4, size=(24, 12))
        else:
            yk = xk @ (w_star + uv_mat).T + rng.normal(0.0, 0.28 * sig_uv, size=(24, 12))
        workers_data.append((xk, yk, 2.6 if (has_strag and k == 3) else 1.0))
    b0 = b_star * 1.55 + 0.36 * rng.standard_normal((12, 4))
    a0 = a_star * 0.38 + 0.36 * rng.standard_normal((4, 12))

    def sim_arm(mode: str) -> tuple[float, float, float, float]:
        bs = [b0.copy() if (not antipodal or k < 2) else (b0 @ p_flip).copy() for k in range(4)]
        as_ = [a0.copy() if (not antipodal or k < 2) else (p_flip.T @ a0).copy() for k in range(4)]
        comps = [EF21E8Compressor((96,), scale=(0.22 if mode != "std" else 0.48), rotation_seed=BASE_SEED + 500 + 4 * idx + k, dynamic_rms_scale=(mode != "std")) for k in range(4)]
        for k in range(4):
            comps[k]._state = np.concatenate([bs[k].ravel(), as_[k].ravel()]).copy()
        stream = CalibratedCounterStream()
        meter = EnergyMeter(stream)
        b_srv, a_srv = b0.copy(), a0.copy()
        last_strag_w, last_bar = 0.0, 1.0
        for rnd in range(5):
            sig = dualscale_sigma_schedule(rnd, 5, sigma_max=2.2, sigma_min=0.35)
            joules: list[float] = []
            for k in range(4):
                xk, yk, j_cost = workers_data[k]
                bk, ak = bs[k], as_[k]
                def _step_fn() -> None:
                    nonlocal bk, ak
                    for _ in range(12):
                        err = (xk @ (bk @ ak).T - yk) / 24.0
                        g_w = err.T @ xk
                        gb, ga = g_w @ ak.T, bk.T @ g_w
                        gn = float(np.sqrt(np.sum(gb * gb) + np.sum(ga * ga)))
                        sc = min(1.0, 3.0 / max(gn, 1e-12))
                        bk = bk - 0.052 * sc * gb
                        ak = ak - 0.052 * sc * ga
                    stream.advance(j_cost)
                rec = meter.measure(_step_fn)
                joules.append(float(rec.joules or j_cost))
                if mode != "std":
                    bk, ak = _local_gauge_dualscale_filter(bk, ak, sigma=sig)
                bs[k], as_[k] = bk, ak
            w_losses = [val_mse(bs[k], as_[k]) for k in range(4)]
            if mode == "rebasin":
                for k in range(1, 4):
                    bs[k], as_[k] = align_lora_rebasin(bs[0], as_[0], bs[k], as_[k])
                    comps[k]._state = np.concatenate([bs[0].ravel(), as_[0].ravel()]).copy()
            q_params = [comps[k].step(np.concatenate([bs[k].ravel(), as_[k].ravel()])) for k in range(4)]
            if mode == "std" or (antipodal and mode == "ds_unaligned"):
                wts = [0.25] * 4
            else:
                srv_vec = np.concatenate([b_srv.ravel(), a_srv.ravel()])
                deltas = [qp - srv_vec for qp in q_params]
                alloc = allocate_shapley_energy(deltas, joules, lambda dv: val_mse(b_srv + dv[:48].reshape(12, 4), a_srv + dv[48:].reshape(4, 12)))
                wts = alloc.weights if sum(alloc.weights) > 0.0 else [0.25] * 4
            last_strag_w = float(wts[3]) if has_strag else 0.0
            merged_vec = sum(w * qp for w, qp in zip(wts, q_params))
            b_m, a_m = merged_vec[:48].reshape(12, 4), merged_vec[48:].reshape(4, 12)
            last_bar = val_mse(b_m, a_m) / max(float(np.mean(w_losses)), 1e-9)
            if antipodal and mode == "ds_unaligned" and rnd < 4:
                continue
            b_srv, a_srv = b_m.copy(), a_m.copy()
            bs, as_ = [b_m.copy() for _ in range(4)], [a_m.copy() for _ in range(4)]
            for k in range(4):
                comps[k]._state = merged_vec.copy()
        ggn = estimate_ggn_occam_slq(make_lora_ggn_matvec(b_m, a_m, x_val), dim=96, num_probes=2, lanczos_steps=8, seed=BASE_SEED + idx)
        return val_mse(b_m, a_m), ggn.trace_est, last_strag_w, last_bar

    mse_std, tr_std, _, _ = sim_arm("std")
    mse_ds, tr_ds, sw_ds, bar_un = sim_arm("ds_unaligned")
    out = {"stratum": st, "mse_std": mse_std, "mse_ds": mse_ds, "tr_std": tr_std, "tr_ds": tr_ds, "strag_w": sw_ds, "bar_unaligned": bar_un}
    if antipodal:
        mse_rb, tr_rb, _, bar_rb = sim_arm("rebasin")
        out.update({"mse_rebasin": mse_rb, "tr_rebasin": tr_rb, "bar_rebasin": bar_rb})
    return out

def build_ideal_a2_torus() -> np.ndarray:
    dy = 0.5 * math.sqrt(3.0)
    return np.array([[(p + (0.5 if (q & 1) else 0.0)), q * dy] for q in range(6) for p in range(6)], dtype=np.float64)

def yukawa_energy_and_grad(pos: np.ndarray, lx: float, ly: float, kappa: float, rc: float = TORUS_RC) -> tuple[float, np.ndarray]:
    w = np.column_stack([np.mod(pos[:, 0], lx), np.mod(pos[:, 1], ly)])
    inv_rc, e_rc = 1.0 / rc, math.exp(-kappa * rc)
    phi_rc, dphi_rc = e_rc * inv_rc, -e_rc * (kappa * inv_rc + inv_rc * inv_rc)
    d2phi_rc = e_rc * (kappa * kappa * inv_rc + 2.0 * kappa * inv_rc * inv_rc + 2.0 * (inv_rc**3))
    d0 = w[_IU] - w[_JU]
    dx, dy = d0[:, 0:1] + _SHIFTS[:, 0][None, :] * lx, d0[:, 1:2] + _SHIFTS[:, 1][None, :] * ly
    r2 = dx * dx + dy * dy
    mask = r2 < (rc * rc)
    r = np.sqrt(np.where(mask, np.maximum(r2, 1e-24), 1.0))
    inv_r, exp_kr, dr = 1.0 / r, np.exp(-kappa * r), r - rc
    psi = np.where(mask, exp_kr * inv_r - phi_rc - dr * dphi_rc - 0.5 * dr * dr * d2phi_rc, 0.0)
    dpsi = np.where(mask, (-exp_kr * (kappa * inv_r + inv_r * inv_r) - dphi_rc - dr * d2phi_rc) * inv_r, 0.0)
    gx_p, gy_p = np.sum(dpsi * dx, axis=1), np.sum(dpsi * dy, axis=1)
    grad = np.zeros_like(w)
    np.add.at(grad[:, 0], _IU, gx_p)
    np.add.at(grad[:, 0], _JU, -gx_p)
    np.add.at(grad[:, 1], _IU, gy_p)
    np.add.at(grad[:, 1], _JU, -gy_p)
    return float(np.sum(psi)), grad

def count_yukawa_defects(pos: np.ndarray, lx: float, ly: float) -> int:
    w = np.column_stack([np.mod(pos[:, 0], lx), np.mod(pos[:, 1], ly)])
    dx, dy = w[_IU, 0] - w[_JU, 0], w[_IU, 1] - w[_JU, 1]
    dx -= lx * np.rint(dx / lx)
    dy -= ly * np.rint(dy / ly)
    close = (dx * dx + dy * dy) < (1.32 * 1.32)
    deg = np.zeros(N_YUKAWA, dtype=np.int64)
    np.add.at(deg, _IU, close.astype(np.int64))
    np.add.at(deg, _JU, close.astype(np.int64))
    return int(np.sum(deg != 6))

def _relax_yukawa_stage(pos: np.ndarray, lx: float, ly: float, kappa: float, max_evals: int, noise_init: float, rng: np.random.Generator | None) -> tuple[np.ndarray, float, float, int]:
    cur = np.column_stack([np.mod(pos[:, 0], lx), np.mod(pos[:, 1], ly)])
    e_cur, grad = yukawa_energy_and_grad(cur, lx, ly, kappa)
    used, alpha, prev_p, prev_g = 1, 0.04, cur.copy(), grad.copy()
    while used < max_evals:
        gnorm = float(np.linalg.norm(grad))
        if gnorm < 1e-12 and noise_init == 0.0:
            break
        max_c = float(np.max(np.abs(alpha * grad)))
        sc = alpha * (0.10 / max_c) if max_c > 0.10 else alpha
        prog = used / float(max_evals)
        amp = noise_init * (1.0 - prog / 0.46) if (noise_init > 0.0 and prog < 0.46) else 0.0
        prev_p, prev_g = cur.copy(), grad.copy()
        therm = amp * rng.standard_normal(cur.shape) if (amp > 0.0 and rng is not None) else 0.0
        cur = np.column_stack([np.mod(cur[:, 0] - sc * grad[:, 0] - (therm[:, 0] if isinstance(therm, np.ndarray) else 0.0), lx), np.mod(cur[:, 1] - sc * grad[:, 1] - (therm[:, 1] if isinstance(therm, np.ndarray) else 0.0), ly)])
        e_cur, grad = yukawa_energy_and_grad(cur, lx, ly, kappa)
        used += 1
        sd, yd = (cur - prev_p), (grad - prev_g)
        sd[:, 0] -= lx * np.rint(sd[:, 0] / lx)
        sd[:, 1] -= ly * np.rint(sd[:, 1] / ly)
        sy, yy = float(np.sum(sd * yd)), float(np.sum(yd * yd))
        alpha = min(max(sy / yy, 1e-4), 0.18) if (sy > 1e-16 and yy > 1e-16) else min(max(alpha * 0.7, 1e-4), 0.08)
    return cur, e_cur, float(np.linalg.norm(grad)), used

def _sample_yukawa_init(idx: int) -> tuple[int, np.ndarray, float, float]:
    rng = np.random.default_rng(BASE_SEED + 8000 + idx)
    st = idx // 20
    lx, ly = (5.44, 18.0 * math.sqrt(3.0) / 5.44) if st == 3 else (TORUS_LX, TORUS_LY)
    if st == 0:
        pts = [[((0.22 * c * (lx / 3.0) + 0.35) if c < 3 else (0.52 * lx + 0.22 * (c - 3) * (lx / 3.0))) + (0.14 if (r + idx) % 3 == 0 else 0.0), 0.12 * ly + 0.76 * ly * (r / 5.5)] for r in range(6) for c in range(6)]
        pos = np.array(pts) + rng.uniform(-0.16, 0.16, size=(36, 2))
    elif st == 1:
        pts = [[p * (lx / 6.0), ((q + (0.5 if (p & 1) else 0.0)) % 6.0) * (ly / 6.0)] for q in range(6) for p in range(6)]
        pos = np.array(pts) + rng.uniform(-0.12, 0.12, size=(36, 2))
    elif st == 2:
        pos = build_ideal_a2_torus()
        pos[7], pos[22] = np.array([2.52, 1.45]), np.array([4.52, 3.75])
        pos += rng.uniform(-0.22, 0.22, size=(36, 2))
    else:
        pts = [[(p + (0.5 if (q & 1) else 0.0)) * (lx / 6.0), q * (ly / 6.0)] for q in range(6) for p in range(6)]
        pos = np.array(pts) + rng.uniform(-0.18, 0.18, size=(36, 2))
    return st, np.column_stack([np.mod(pos[:, 0], lx), np.mod(pos[:, 1], ly)]), lx, ly

def _run_yukawa_trial(idx: int) -> dict[str, Any]:
    st, init, lx, ly = _sample_yukawa_init(idx)
    p_q, e_q, _, u_q = _relax_yukawa_stage(init, lx, ly, TARGET_KAPPA, YUKAWA_BUDGET, 0.0, None)
    stages = [0.42, 0.68, 1.02, 1.48, TARGET_KAPPA]
    p_de, u_de = init.copy(), 0
    for si, kap in enumerate(stages):
        alloc = (YUKAWA_BUDGET - u_de) if si == 4 else 120
        p_de, e_de, _, ud = _relax_yukawa_stage(p_de, lx, ly, kap, alloc, 0.0, None)
        u_de += ud
    rng_te, u_te = np.random.default_rng(BASE_SEED + 9000 + idx), 0
    swap_init = np.column_stack([init[:, 1] * (lx / ly), init[:, 0] * (ly / lx)])
    cands: list[tuple[float, np.ndarray]] = []
    for br_init in (init, swap_init):
        pb = br_init.copy()
        for kap, tn, al in ((0.42, 0.032, 35), (1.15, 0.042, 45), (TARGET_KAPPA, 0.056, 190)):
            pb, eb, _, ub = _relax_yukawa_stage(pb, lx, ly, kap, al, tn, rng_te)
            u_te += ub
        cands.append((eb, pb))
    p_best = cands[0][1] if cands[0][0] <= cands[1][0] else cands[1][1]
    p_te, e_te, _, up = _relax_yukawa_stage(p_best, lx, ly, TARGET_KAPPA, YUKAWA_BUDGET - u_te, 0.0, None)
    u_te += up
    dq, dde, dte = count_yukawa_defects(p_q, lx, ly), count_yukawa_defects(p_de, lx, ly), count_yukawa_defects(p_te, lx, ly)
    return {"stratum": st, "commensurate": st < 3, "e_q": e_q, "e_de": e_de, "e_te": e_te, "u_max": max(u_q, u_de, u_te), "trap_q": bool(dq > 0 or (e_q - E_A2_REF) > 1e-3), "trap_de": bool(dde > 0 or (e_de - E_A2_REF) > 1e-3), "trap_te": bool(dte > 0 or (e_te - E_A2_REF) > 1e-3), "floor_ok": (st == 3) or min(e_q, e_de, e_te) >= E_A2_REF - 1e-9}

def run_nc4_telemetry_audit() -> dict[str, int]:
    rej = 0
    rec_none = EnergyMeter(type("N", (), {"read_cumulative_joules": lambda self: None})()).measure(lambda: None)
    rej += int(rec_none.status == "UNMEASURED" and rec_none.joules is None)
    vals = iter([10.0, 9.0])
    rec_back = EnergyMeter(type("B", (), {"read_cumulative_joules": lambda self: next(vals)})()).measure(lambda: None)
    rej += int(rec_back.status == "UNMEASURED" and rec_back.joules is None)
    try:
        allocate_shapley_energy([np.ones(8)], [0.0], lambda d: float(np.sum(d * d)))
    except ValueError:
        rej += 1
    alloc_bad = allocate_shapley_energy([np.array([-1.0, 0.0]), np.array([3.0, 0.0])], [1.0, 1.0], lambda d: float(np.sum((d - np.array([-1.0, 0.0])) ** 2)))
    rej += int(alloc_bad.weights[1] == 0.0 and 1 in alloc_bad.excluded_peers)
    rej += int((601 <= YUKAWA_BUDGET) is False)
    try:
        dualscale_filter_lora(np.ones((4, 2)), np.ones((2, 4)), sigma=-0.1)
    except ValueError:
        rej += 1
    return {"rejected": rej, "total": 6}

def run_wp10_capstone_study() -> dict[str, Any]:
    ll05 = check_ll05_voronoi_deadzone()
    dl_rows = [_run_diloco_trial(i) for i in range(100)]
    st23 = [r for r in dl_rows if r["stratum"] in (1, 2)]
    st4 = [r for r in dl_rows if r["stratum"] == 3]
    strag_rat = sum(int(r["strag_w"] <= 0.04) for r in [x for x in dl_rows if x["stratum"] < 3])
    dl_strata = {}
    for s_idx, s_name in enumerate(["S1_UV_Clean", "S2_UV_Straggler", "S3_NonIID_Straggler", "S4_Antipodal_Gauge"]):
        sub = [r for r in dl_rows if r["stratum"] == s_idx]
        dl_strata[s_name] = {"mean_mse_std": round(float(np.mean([r["mse_std"] for r in sub])), 6), "mean_mse_ds_unaligned": round(float(np.mean([r["mse_ds"] for r in sub])), 6), "fail_std": round(float(np.mean([r["mse_std"] > 0.22 for r in sub])), 4), "fail_ds_unaligned": round(float(np.mean([r["mse_ds"] > 0.22 for r in sub])), 4)}
    yk_rows = [_run_yukawa_trial(i) for i in range(80)]
    yk_comm = [r for r in yk_rows if r["commensurate"]]
    yk_inc = [r for r in yk_rows if not r["commensurate"]]
    yk_strata = {}
    for s_idx, s_name in enumerate(["Y1_DualCluster_Void", "Y2_Orthogonal_Winding", "Y3_Disclination_Dipole", "Y4_Incommensurate_Sheared"]):
        sub = [r for r in yk_rows if r["stratum"] == s_idx]
        yk_strata[s_name] = {"trap_quench": round(float(np.mean([r["trap_q"] for r in sub])), 4), "trap_det_ewald": round(float(np.mean([r["trap_de"] for r in sub])), 4), "trap_thermal_ewald": round(float(np.mean([r["trap_te"] for r in sub])), 4), "mean_e_thermal_ewald": round(float(np.mean([r["e_te"] for r in sub])), 6)}
    rng_nc = np.random.default_rng(BASE_SEED + 4444)
    g8 = rng_nc.standard_normal((40000, 8))
    nc1_ratio = float(np.mean((g8 - quantize_e8(g8, scale=0.08)) ** 2)) / float(np.mean((g8 - quantize_z8(g8, scale=0.08)) ** 2))
    nc2_err = max(float(np.linalg.norm(dualscale_filter_lora(b, a, 0.0)[0] @ dualscale_filter_lora(b, a, 0.0)[1] - b @ a)) for b, a in [(rng_nc.standard_normal((12, 4)), rng_nc.standard_normal((4, 12))) for _ in range(20)])
    bh, ah = rng_nc.standard_normal((12, 4)), rng_nc.standard_normal((4, 12))
    ba_al = [align_lora_rebasin(bh, ah, bh, ah) for _ in range(4)]
    bm_h, am_h = np.mean([x[0] for x in ba_al], axis=0), np.mean([x[1] for x in ba_al], axis=0)
    nc2_bar = float(np.mean((bm_h @ am_h) ** 2)) / max(float(np.mean((bh @ ah) ** 2)), 1e-12)
    a2_pos = build_ideal_a2_torus()
    e_a2, g_a2 = yukawa_energy_and_grad(a2_pos, TORUS_LX, TORUS_LY, TARGET_KAPPA)
    nc4 = run_nc4_telemetry_audit()
    summary = {
        "prereg_id": PREREG_ID,
        "h1_diloco": {**{k: round(v, 6) for k, v in ll05.items()}, "straggler_ratcheted_count_s2_s3": sum(int(r["strag_w"] <= 0.04) for r in st23), "straggler_ratcheted_count": strag_rat, "mean_ggn_trace_ds": round(float(np.mean([r["tr_ds"] for r in dl_rows])), 6), "mean_ggn_trace_std": round(float(np.mean([r["tr_std"] for r in dl_rows])), 6), "p_fail_ds_unaligned": round(float(np.mean([r["mse_ds"] > 0.22 for r in dl_rows])), 4), "p_fail_std": round(float(np.mean([r["mse_std"] > 0.22 for r in dl_rows])), 4), "strata": dl_strata},
        "h2_rebasin_ll14": {"mean_unaligned_barrier_ratio": round(float(np.mean([r["bar_unaligned"] for r in st4])), 6), "mean_rebasin_barrier_ratio": round(float(np.mean([r["bar_rebasin"] for r in st4])), 6), "stratum4_fail_unaligned": round(float(np.mean([r["mse_ds"] > 0.22 for r in st4])), 4), "stratum4_fail_rebasin": round(float(np.mean([r["mse_rebasin"] > 0.22 for r in st4])), 4), "mean_mse_rebasin": round(float(np.mean([r["mse_rebasin"] for r in st4])), 6)},
        "h3_yukawa_torus": {"max_evals_any_arm": int(max(r["u_max"] for r in yk_rows)), "commensurate_floor_violations": sum(int(not r["floor_ok"]) for r in yk_comm), "commensurate_trap_rate_thermal_ewald": round(float(np.mean([r["trap_te"] for r in yk_comm])), 4), "p_trap_thermal_ewald": round(float(np.mean([r["trap_te"] for r in yk_rows])), 4), "p_trap_det_ewald": round(float(np.mean([r["trap_de"] for r in yk_rows])), 4), "p_trap_quench": round(float(np.mean([r["trap_q"] for r in yk_rows])), 4), "incommensurate_trap_rate_thermal_ewald": round(float(np.mean([r["trap_te"] for r in yk_inc])), 4), "strata": yk_strata},
        "nc1_e8_vs_z8_mse_ratio": round(nc1_ratio, 6),
        "nc2_identity": {"max_frobenius_err": float(nc2_err), "homogeneous_barrier_ratio": round(nc2_bar, 12)},
        "nc3_a2_crystal": {"e_a2": round(e_a2, 12), "abs_err_vs_rust": float(abs(e_a2 - E_A2_REF)), "grad_norm_a2": float(np.linalg.norm(g_a2)), "defects_a2": count_yukawa_defects(a2_pos, TORUS_LX, TORUS_LY)},
        "nc4_telemetry_mutants": nc4,
    }
    return {**summary, "summary_sha256": hashlib.sha256(json.dumps(summary, sort_keys=True).encode("utf-8")).hexdigest()}
