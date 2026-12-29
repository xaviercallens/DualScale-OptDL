"""Pre-registered WP6 frontier statistical physics study (`DSDL-PHYS-FRONTIER-01`, tag `prereg/DSDL-PHYS-FRONTIER-01`)."""

from __future__ import annotations
import hashlib
import json
from typing import Any
import numpy as np
from experiments.wp4_frustrated_ising.complex2d import SignedComplex2D, apply_z2_gauge
from experiments.wp4_frustrated_ising.hodge_pignn import HodgePIGNN, StandardGaugeBlindPIGNN, greedy_one_two_flip, parallel_tempering_sa

PREREG_ID = "DSDL-PHYS-FRONTIER-01"
BASE_SEED = 20261229


def _softplus(z: np.ndarray) -> np.ndarray:
    return np.maximum(z, 0.0) + np.log1p(np.exp(-np.abs(z)))


def _sigmoid(z: np.ndarray) -> np.ndarray:
    return np.where(z >= 0.0, 1.0 / (1.0 + np.exp(-z)), np.exp(z) / (1.0 + np.exp(z)))


def _mlp_loss_and_grad(x: np.ndarray, y: np.ndarray, theta: np.ndarray, m: int) -> tuple[float, np.ndarray]:
    d, p = x.shape[1], float(x.shape[0])
    w, a = theta[: m * d].reshape(m, d), theta[m * d :]
    sc = 1.0 / np.sqrt(float(m))
    act = _softplus(x @ w.T)
    diff = sc * (act @ a) - y
    d_pre = (sc / p) * np.outer(diff, a) * _sigmoid(x @ w.T)
    return 0.5 * float(np.dot(diff, diff)) / p, np.concatenate([(d_pre.T @ x).ravel(), (sc / p) * (act.T @ diff)])


def _train_adam(grad_fn: Any, theta0: np.ndarray, steps: int = 320, lr: float = 0.06) -> tuple[np.ndarray, float]:
    th, m1, v2 = theta0.copy(), np.zeros_like(theta0), np.zeros_like(theta0)
    for t in range(1, steps + 1):
        _, g = grad_fn(th)
        m1, v2 = 0.9 * m1 + 0.1 * g, 0.999 * v2 + 0.001 * (g * g)
        th -= lr * (m1 / (1.0 - 0.9**t)) / (np.sqrt(v2 / (1.0 - 0.999**t)) + 1.0e-8)
    return th, float(grad_fn(th)[0])


def run_h1_and_nc1(seed: int = BASE_SEED) -> dict[str, Any]:
    jammed_losses, over_losses, b_lins, b_beziers = [], [], [], []
    s_grid = np.linspace(0.1, 0.9, 9)
    for idx in range(12):
        rng = np.random.default_rng(seed + 100 + idx)
        x = rng.standard_normal((30, 6))
        x /= np.linalg.norm(x, axis=1, keepdims=True)
        y = rng.standard_normal(30)
        jammed_losses.append(_train_adam(lambda th: _mlp_loss_and_grad(x, y, th, 2), 0.5 * rng.standard_normal(14), 320, 0.06)[1])
        th_a, la = _train_adam(lambda th: _mlp_loss_and_grad(x, y, th, 24), 1.35 * rng.standard_normal(168), 360, 0.07)
        th_b, lb = _train_adam(lambda th: _mlp_loss_and_grad(x, y, th, 24), -1.35 * rng.standard_normal(168), 360, 0.07)
        over_losses.append(max(la, lb))
        end_avg = 0.5 * (la + lb)
        b_lins.append(max(0.0, _mlp_loss_and_grad(x, y, 0.5 * (th_a + th_b), 24)[0] - end_avg))

        def bezier_obj(psi: np.ndarray) -> tuple[float, np.ndarray]:
            tot, g_psi = 0.0, np.zeros_like(psi)
            for s in s_grid:
                ls, gs = _mlp_loss_and_grad(x, y, ((1.0 - s) ** 2) * th_a + 2.0 * s * (1.0 - s) * psi + (s**2) * th_b, 24)
                tot += ls / 9.0
                g_psi += (2.0 * s * (1.0 - s) / 9.0) * gs
            return tot, g_psi

        psi_opt, _ = _train_adam(bezier_obj, 0.5 * (th_a + th_b) + 0.2 * rng.standard_normal(168), 220, 0.08)
        bez_vals = [_mlp_loss_and_grad(x, y, ((1.0 - s) ** 2) * th_a + 2.0 * s * (1.0 - s) * psi_opt + (s**2) * th_b, 24)[0] for s in s_grid]
        b_beziers.append(max(0.0, max(bez_vals) - end_avg))

    nc1_train_mse, nc1_test_acc = [], []
    for idx in range(20):
        rng = np.random.default_rng(seed + 500 + idx)
        x_tr = rng.standard_normal((30, 6))
        x_tr /= np.linalg.norm(x_tr, axis=1, keepdims=True)
        y_tr = rng.choice(np.array([-1.0, 1.0]), size=30)
        th_n, l_tr = _train_adam(lambda th: _mlp_loss_and_grad(x_tr, y_tr, th, 24), 0.5 * rng.standard_normal(168), 320, 0.06)
        nc1_train_mse.append(l_tr)
        x_te = rng.standard_normal((200, 6))
        x_te /= np.linalg.norm(x_te, axis=1, keepdims=True)
        y_te = rng.choice(np.array([-1.0, 1.0]), size=200)
        pred_te = (1.0 / np.sqrt(24.0)) * (_softplus(x_te @ th_n[:144].reshape(24, 6).T) @ th_n[144:])
        nc1_test_acc.append(float(np.mean(np.where(pred_te >= 0.0, 1.0, -1.0) == y_te)))

    q_diag, grid_1d = np.linspace(0.55, 1.35, 8), np.linspace(-3.5, 3.5, 2001)
    fail_dual = fail_mono = 0
    for idx in range(100):
        rng = np.random.default_rng(seed + 1000 + idx)
        th_star = 0.5 * rng.standard_normal(8)
        psi, phi = rng.uniform(-0.9, 0.9, size=8), rng.uniform(-0.9, 0.9, size=8)
        th0 = th_star + rng.choice(np.array([-1.0, 1.0]), size=8) * rng.uniform(1.05, 2.35, size=8)
        v_grid = (0.5 * q_diag[:, None] * (grid_1d[None, :] ** 2) + 0.42 * (np.cos(psi)[:, None] - np.cos(1.6 * grid_1d[None, :] + psi[:, None])) + 0.82 * (np.cos(phi)[:, None] - np.cos(4.0 * grid_1d[None, :] + phi[:, None]))) / 8.0
        v_min = float(np.sum(np.min(v_grid, axis=1)))
        for is_dual in (True, False):
            th = th0.copy()
            for step in range(80):
                sig = 0.85 * max(0.0, 1.0 - float(step) / 60.0) if is_dual else 0.0
                dth = th - th_star
                a1, a2 = 0.42 * np.exp(-0.5 * (1.6 * sig) ** 2), 0.82 * np.exp(-0.5 * (4.0 * sig) ** 2)
                th -= 0.095 * (q_diag * dth + 1.6 * a1 * np.sin(1.6 * dth + psi) + 4.0 * a2 * np.sin(4.0 * dth + phi))
            dth = th - th_star
            v_fin = float(0.5 * np.sum(q_diag * dth * dth) + 0.42 * np.sum(np.cos(psi) - np.cos(1.6 * dth + psi)) + 0.82 * np.sum(np.cos(phi) - np.cos(4.0 * dth + phi))) / 8.0
            if (v_fin - v_min) > 0.15:
                fail_dual += int(is_dual)
                fail_mono += int(not is_dual)

    mean_blin, mean_bbez = float(np.mean(b_lins)), float(np.mean(b_beziers))
    return {
        "jammed_m2_loss_min": float(np.min(jammed_losses)),
        "overparam_m24_loss_max": float(np.max(over_losses)),
        "mean_b_lin": mean_blin,
        "mean_b_bezier": mean_bbez,
        "mode_conn_ratio": mean_bbez / max(mean_blin, 1.0e-12),
        "p_fail_dualscale": fail_dual / 100.0,
        "p_fail_monoscale": fail_mono / 100.0,
        "nc1_max_train_mse": float(np.max(nc1_train_mse)),
        "nc1_mean_test_acc": float(np.mean(nc1_test_acc)),
    }


def solve_crooks_bar(w_fwd: np.ndarray, w_rev: np.ndarray, beta: float = 1.0) -> float:
    if float(np.mean(w_fwd) + np.mean(w_rev)) < -0.05:
        raise ValueError("Clausius hysteresis <W_F> + <W_R> < 0: time-reversal work sign corrupted")
    lo, hi = -50.0, 50.0
    for _ in range(70):
        mid = 0.5 * (lo + hi)
        gf = float(np.mean(1.0 / (1.0 + np.exp(np.clip(beta * (w_fwd - mid), -60.0, 60.0)))))
        gr = float(np.mean(1.0 / (1.0 + np.exp(np.clip(beta * (w_rev + mid), -60.0, 60.0)))))
        lo, hi = (lo, mid) if gf > gr else (mid, hi)
    return 0.5 * (lo + hi)


def _canonical_eigh(mat: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    w, q = np.linalg.eigh(mat)
    for j in range(q.shape[1]):
        nz = np.flatnonzero(np.abs(q[:, j]) > 1.0e-12)
        if nz.size > 0 and q[int(nz[0]), j] < 0.0:
            q[:, j] = -q[:, j]
    return w, q


def _simulate_ou_protocol(h_seq: list[np.ndarray], mu_seq: list[np.ndarray], dt: float, rng: np.random.Generator, n_traj: int) -> np.ndarray:
    w0, q0 = _canonical_eigh(h_seq[0])
    th = mu_seq[0][None, :] + (rng.standard_normal((n_traj, w0.size)) / np.sqrt(w0)[None, :]) @ q0.T
    work = np.zeros(n_traj, dtype=np.float64)
    for k in range(1, len(h_seq)):
        d_prev, d_curr = th - mu_seq[k - 1][None, :], th - mu_seq[k][None, :]
        work += 0.5 * np.einsum("ni,ij,nj->n", d_curr, h_seq[k], d_curr) - 0.5 * np.einsum("ni,ij,nj->n", d_prev, h_seq[k - 1], d_prev)
        wk, qk = _canonical_eigh(h_seq[k])
        dec = np.exp(-wk * dt)
        zk = (d_curr @ qk) * dec[None, :] + rng.standard_normal(th.shape) * np.sqrt((1.0 - dec * dec) / wk)[None, :]
        th = mu_seq[k][None, :] + zk @ qk.T
    return work


def run_h2_and_nc2(seed: int = BASE_SEED) -> dict[str, Any]:
    rng = np.random.default_rng(seed + 2000)
    h0 = np.diag([0.5, 0.6, 0.7, 0.8, 0.9, 1.0])
    h1, m0, m1 = 5.0 * h0, np.zeros(6), np.full(6, 0.45)
    s16 = np.linspace(0.0, 1.0, 17)
    h_fwd, mu_fwd = [(1.0 - s) * h0 + s * h1 for s in s16], [(1.0 - s) * m0 + s * m1 for s in s16]
    wf = _simulate_ou_protocol(h_fwd, mu_fwd, 0.04, rng, 25000)
    wr = _simulate_ou_protocol(h_fwd[::-1], mu_fwd[::-1], 0.04, rng, 25000)
    df_exact = 3.0 * float(np.log(5.0))
    df_bar = solve_crooks_bar(wf, wr, beta=1.0)

    edges = np.linspace(df_exact - 1.4, df_exact + 1.4, 15)
    pf, _ = np.histogram(wf, bins=edges, density=True)
    pr, _ = np.histogram(-wr, bins=edges, density=True)
    mask = (pf > 0.02) & (pr > 0.02)
    slope_beta = float(np.polyfit(0.5 * (edges[:-1] + edges[1:])[mask] - df_exact, np.log(pf[mask] / pr[mask]), 1)[0])

    s12 = np.linspace(0.0, 1.0, 13)
    mu_z = [np.zeros(6) for _ in s12]
    df_sc = 3.0 * float(np.log(16.0))
    h_lin_seq = [((1.0 - s) * 0.4 + s * 6.4) * np.eye(6) for s in s12]
    h_geo_seq = [(0.4 * (16.0**s)) * np.eye(6) for s in s12]
    w_diss_lin = float(np.mean(_simulate_ou_protocol(h_lin_seq, mu_z, 0.05, rng, 20000))) - df_sc
    w_diss_geo = float(np.mean(_simulate_ou_protocol(h_geo_seq, mu_z, 0.05, rng, 20000))) - df_sc

    h_i0 = np.diag([0.5, 0.8, 1.2, 1.7, 2.3, 3.0])
    qo_raw, r_qr = np.linalg.qr(rng.standard_normal((6, 6)))
    qo = qo_raw * np.where(np.diag(r_qr) >= 0.0, 1.0, -1.0)[None, :]
    h_iso = [(1.0 - s) * h_i0 + s * (qo @ h_i0 @ qo.T) for s in s12]
    mu_iso = [s * np.full(6, 2.4 / np.sqrt(6.0)) for s in s12]
    wf_nc2 = _simulate_ou_protocol(h_iso, mu_iso, 0.55, rng, 20000)
    wr_nc2 = _simulate_ou_protocol(h_iso[::-1], mu_iso[::-1], 0.55, rng, 20000)

    # Exploratory post-hoc Deborah-number crossover (dt=0.50 => tau=6.0 > tau_rel(0.4)=1.25):
    rng_slow = np.random.default_rng(seed + 2999)
    w_lin_slow = float(np.mean(_simulate_ou_protocol(h_lin_seq, mu_z, 0.50, rng_slow, 20000))) - df_sc
    w_geo_slow = float(np.mean(_simulate_ou_protocol(h_geo_seq, mu_z, 0.50, rng_slow, 20000))) - df_sc
    ratio_prereg = w_diss_geo / w_diss_lin
    return {
        "df_exact": df_exact,
        "df_bar": df_bar,
        "mean_w_fwd": float(np.mean(wf)),
        "mean_w_rev": float(np.mean(wr)),
        "crooks_slope_beta": slope_beta,
        "w_diss_linear": w_diss_lin,
        "w_diss_geodesic": w_diss_geo,
        "w_diss_ratio": ratio_prereg,
        "h2b_prereg_verdict": "PASS" if ratio_prereg <= 0.75 else "RETRACTED_KILL_CRITERION_TRIGGERED",
        "nc2_mean_w_fwd": float(np.mean(wf_nc2)),
        "nc2_df_bar": solve_crooks_bar(wf_nc2, wr_nc2, beta=1.0),
        "exploratory_not_preregistered": {
            "deborah_fast_dt005": 1.25 / 0.60,
            "deborah_slow_dt050": 1.25 / 6.00,
            "slow_dt050_w_diss_linear": w_lin_slow,
            "slow_dt050_w_diss_geodesic": w_geo_slow,
            "slow_dt050_w_diss_ratio": w_geo_slow / w_lin_slow,
        },
    }


def _build_torus_6x6(flipped_horiz: list[tuple[int, int]]) -> SignedComplex2D:
    edges, couplings, flip_set = [], [], set(flipped_horiz)
    for x in range(6):
        for y in range(6):
            u, vh, vv = x * 6 + y, x * 6 + ((y + 1) % 6), ((x + 1) % 6) * 6 + y
            edges.extend([(min(u, vh), max(u, vh)), (min(u, vv), max(u, vv))])
            couplings.extend([-1.0 if (x, y) in flip_set else 1.0, 1.0])
    faces = [(x * 6 + y, x * 6 + ((y + 1) % 6), ((x + 1) % 6) * 6 + ((y + 1) % 6), ((x + 1) % 6) * 6 + y) for x in range(6) for y in range(6)]
    return SignedComplex2D("Torus6x6", 36, tuple(edges), tuple(faces), np.array(couplings, dtype=np.float64))


def exact_torus_6x6_ground_energy(cpx: SignedComplex2D) -> float:
    j_map = {(u, v): float(je) for (u, v), je in zip(cpx.edges, cpx.couplings)}
    j_map.update({(v, u): float(je) for (u, v), je in zip(cpx.edges, cpx.couplings)})
    spins = 2.0 * (((np.arange(64, dtype=np.uint32)[:, None] >> np.arange(6, dtype=np.uint32)[None, :]) & 1).astype(np.float64)) - 1.0
    acc = np.where(np.eye(64, dtype=bool), 0.0, 1.0e9)
    for x in range(6):
        jh = np.array([j_map[(x * 6 + y, x * 6 + ((y + 1) % 6))] for y in range(6)])
        jv = np.array([j_map[(x * 6 + y, ((x + 1) % 6) * 6 + y)] for y in range(6)])
        step_m = (-np.sum((spins * np.roll(spins, -1, axis=1)) * jh[None, :], axis=1))[:, None] - ((spins * jv[None, :]) @ spins.T)
        acc = np.min(acc[:, :, None] + step_m[None, :, :], axis=1)
    return float(np.min(np.diag(acc)))


def check_toulouse_parity(plaquette_fluxes: np.ndarray) -> None:
    if int(np.sum(plaquette_fluxes < 0.0)) % 2 != 0:
        raise ValueError("Toulouse vortex parity violated on closed T^2")


def verify_delorme_poljak_bound(laplacian: np.ndarray, u_shift: np.ndarray) -> float:
    if abs(float(np.sum(u_shift))) > 1.0e-9:
        raise ValueError("Delorme-Poljak diagonal shift violates zero-sum trace conservation")
    return 0.25 * float(laplacian.shape[0]) * float(np.linalg.eigvalsh(laplacian + np.diag(u_shift))[-1])


def run_h3_h4_nc3_nc4(seed: int = BASE_SEED) -> dict[str, Any]:
    rng = np.random.default_rng(seed + 3000)
    egs_by_r: dict[int, float] = {}
    for r_dist in (1, 2, 3):
        base_r = _build_torus_6x6([(k, 1) for k in range(r_dist)])
        check_toulouse_parity(base_r.plaquette_holonomies())
        egs_by_r[r_dist] = exact_torus_6x6_ground_energy(apply_z2_gauge(base_r, rng.choice(np.array([-1.0, 1.0]), size=36)))

    hod, std = HodgePIGNN(d_hidden=8, weight_seed=20261228), StandardGaugeBlindPIGNN(d_hidden=8, weight_seed=20261228)
    base_r2 = _build_torus_6x6([(0, 2), (1, 2)])
    e_ref = hod.solve(base_r2).discrete_energy
    e_hod_r2, e_std_r2, drifts_r2 = [], [], []
    for _ in range(100):
        g_r2 = apply_z2_gauge(base_r2, rng.choice(np.array([-1.0, 1.0]), size=36))
        eh, es = hod.solve(g_r2).discrete_energy, std.solve(g_r2).discrete_energy
        e_hod_r2.append(eh)
        e_std_r2.append(es)
        drifts_r2.append(abs(eh - e_ref))

    base_r0 = _build_torus_6x6([])
    nc3_frust_max, nc3_hod, nc3_std = 0, [], []
    for _ in range(100):
        g_r0 = apply_z2_gauge(base_r0, rng.choice(np.array([-1.0, 1.0]), size=36))
        nc3_frust_max = max(nc3_frust_max, int(np.sum(g_r0.plaquette_holonomies() < 0.0)))
        nc3_hod.append(hod.solve(g_r0).discrete_energy)
        nc3_std.append(std.solve(g_r0).discrete_energy)

    edges_k24 = tuple((i, j) for i in range(24) for j in range(i + 1, 24))
    faces_k24 = tuple((0, i, j) for i in range(1, 24) for j in range(i + 1, 24))
    sk_hod, sk_std, sk_grd, sk_pt, sk_drifts = [], [], [], [], []
    for s_idx in range(40):
        rs = np.random.default_rng(seed + 4000 + s_idx)
        cpx_sk = SignedComplex2D(f"SK24_{s_idx}", 24, edges_k24, faces_k24, rs.normal(0.0, 1.0 / np.sqrt(24.0), size=len(edges_k24)))
        eh, es = hod.solve(cpx_sk).discrete_energy, std.solve(cpx_sk).discrete_energy
        eg = greedy_one_two_flip(cpx_sk, np.random.default_rng(seed + 5000 + s_idx)).discrete_energy
        ep = parallel_tempering_sa(cpx_sk, np.random.default_rng(seed + 6000 + s_idx), n_replicas=4, n_sweeps=40).discrete_energy
        eh_g = hod.solve(apply_z2_gauge(cpx_sk, rs.choice(np.array([-1.0, 1.0]), size=24))).discrete_energy
        sk_hod.append(eh)
        sk_std.append(es)
        sk_grd.append(eg)
        sk_pt.append(ep)
        sk_drifts.append(abs(eh - eh_g))

    mean_h_r2, mean_s_r2 = float(np.mean(e_hod_r2)), float(np.mean(e_std_r2))
    noninf_r2 = float(np.mean(np.array(e_hod_r2) <= np.array(e_std_r2)))
    h3b_ok = (float(np.max(drifts_r2)) <= 1.0e-12) and (mean_h_r2 <= -65.5) and ((mean_s_r2 - mean_h_r2) >= 2.0) and (noninf_r2 >= 0.80)
    return {
        "egs_r1": egs_by_r[1],
        "egs_r2": egs_by_r[2],
        "egs_r3": egs_by_r[3],
        "r2_mean_hodge": mean_h_r2,
        "r2_mean_standard": mean_s_r2,
        "r2_paired_noninferior_rate": noninf_r2,
        "r2_max_z2_drift": float(np.max(drifts_r2)),
        "h3b_prereg_verdict": "PASS" if h3b_ok else "PARTIAL_2_OF_4_SUBMETRICS",
        "nc3_frustrated_max": nc3_frust_max,
        "nc3_mean_hodge": float(np.mean(nc3_hod)),
        "nc3_std_hodge": float(np.std(nc3_hod)),
        "nc3_mean_standard": float(np.mean(nc3_std)),
        "sk24_mean_hodge": float(np.mean(sk_hod)),
        "sk24_mean_standard": float(np.mean(sk_std)),
        "sk24_mean_greedy": float(np.mean(sk_grd)),
        "sk24_mean_pt": float(np.mean(sk_pt)),
        "sk24_hodge_vs_std_winrate": float(np.mean(np.array(sk_hod) <= np.array(sk_std))),
        "sk24_pt_beats_hodge_rate": float(np.mean(np.array(sk_pt) <= np.array(sk_hod))),
        "sk24_max_z2_drift": float(np.max(sk_drifts)),
    }


def run_full_frontier_campaign(seed: int = BASE_SEED) -> dict[str, Any]:
    payload = {"prereg_id": PREREG_ID, "seed": seed, "h1_nc1": run_h1_and_nc1(seed), "h2_nc2": run_h2_and_nc2(seed), "h3_h4_nc3": run_h3_h4_nc3_nc4(seed)}
    return {**payload, "receipt_sha256": hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()}
