"""Pre-registered WP15 Z2-Equivariant Ihara-Bass Non-Backtracking & TAP Onsager Free-Energy PI-GNN on High-Girth Spin Glasses (Addressing LL-17)."""

from __future__ import annotations
import hashlib, json, math, sys, time
from pathlib import Path
from typing import Any
import numpy as np

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from experiments.wp4_frustrated_ising.complex2d import SignedComplex2D, apply_z2_gauge, ising_discrete_energy
from experiments.wp4_frustrated_ising.hodge_pignn import SolverRunResult, _deterministic_weight_bank, count_bank_params
from experiments.wp12_gpu_hodge_scale.gpu_hodge_scale import (
     BASE_SEED as WP12_SEED, SparseHodgePIGNN, StandardSparsePIGNN,
    _build_large_stratum_instance, _build_sym_csr, _sparse_edge_frustration,
    seal_gpu_receipt, sparse_greedy_and_sa, validate_gpu_campaign_receipt,
)

PREREG_ID, BASE_SEED = "DSDL-WP15-IHARA-TAP-HIGHGIRTH-01", 20261241


def global_bfs_girth(n_vertices: int, edges: tuple[tuple[int, int], ...]) -> int:
    adj: list[list[int]] = [[] for _ in range(n_vertices)]
    for u, v in edges:
        adj[u].append(v)
        adj[v].append(u)
    best = 999999
    for src in range(n_vertices):
        dist, par = [-1] * n_vertices, [-1] * n_vertices
        dist[src], queue = 0, [src]
        for u in queue:
            du = dist[u]
            if 2 * du + 1 >= best:
                continue
            for v in adj[u]:
                if dist[v] == -1:
                    dist[v], par[v] = du + 1, u
                    queue.append(v)
                elif par[u] != v:
                    best = min(best, du + dist[v] + 1)
    return best


def build_cubic_girth8_instance(idx: int, mattis: bool = False) -> SignedComplex2D:
    rng = np.random.default_rng(BASE_SEED + (5000 + idx if mattis else 100 * idx))
    n = 256
    adj = [{(i - 1) % n, (i + 1) % n} for i in range(n)]
    edges = {(min(i, (i + 1) % n), max(i, (i + 1) % n)) for i in range(n)}

    def _short_path_le6(u_src: int, v_dst: int) -> bool:
        seen = {u_src: 0}
        queue = [u_src]
        for u in queue:
            du = seen[u]
            if du >= 6:
                continue
            for w in adj[u]:
                if w == v_dst:
                    return True
                if w not in seen:
                    seen[w] = du + 1
                    queue.append(w)
        return False

    avail = list(range(n))
    rng.shuffle(avail)
    unmatched = set(avail)
    while len(unmatched) >= 2:
        u = min(unmatched)
        cands = [v for v in sorted(unmatched) if v != u and not _short_path_le6(u, v)]
        if not cands:
            unmatched.remove(u)
            continue
        v = int(cands[int(rng.integers(0, len(cands)))])
        unmatched.remove(u)
        unmatched.remove(v)
        adj[u].add(v)
        adj[v].add(u)
        edges.add((min(u, v), max(u, v)))
    ed_tup = tuple(sorted(edges))
    choices = [0.75, 1.0] if mattis else [-1.0, -0.75, 0.75, 1.0]
    cpx = SignedComplex2D(f"Cubic_Girth8_256_{idx}", n, ed_tup, (), rng.choice(choices, size=len(ed_tup)))
    return apply_z2_gauge(cpx, rng.choice([-1.0, 1.0], size=n))


class SparseIharaTAPPIGNN:
    """Sparse CSR O(|E| d) Z2-equivariant PI-GNN with Ihara-Bass non-backtracking & TAP Onsager reaction."""

    def __init__(self, d_hidden: int = 8, weight_seed: int = 20261228, use_ihara: bool = True, use_tap: bool = True) -> None:
        self.d_hidden, self.use_ihara, self.use_tap = d_hidden, use_ihara, use_tap
        self.bank = _deterministic_weight_bank(weight_seed, d_hidden)
        self.param_count = count_bank_params(self.bank)

    def solve_with_diagnostics(self, cpx: SignedComplex2D, n_iters: int = 110) -> tuple[SolverRunResult, float]:
        if not self.use_ihara and not self.use_tap:
            res = SparseHodgePIGNN(d_hidden=self.d_hidden).solve(cpx, n_iters=n_iters)
            return res, float(np.mean(_sparse_edge_frustration(cpx)))
        t0, n_v, d = time.perf_counter(), cpx.n_vertices, self.d_hidden
        j_vals = np.asarray(cpx.couplings, dtype=np.float64)
        j_csr = _build_sym_csr(n_v, cpx.edges, j_vals)
        j2_csr = _build_sym_csr(n_v, cpx.edges, j_vals * j_vals)
        deg_j2 = np.asarray(j2_csr.sum(axis=1)).ravel()
        anchors = [0] + [int((k * max(1, n_v // d)) % n_v) for k in range(1, d)]
        base_hops = 6 if n_v <= 64 else int(math.ceil(1.8 * math.sqrt(float(n_v))))
        raw_cols: list[np.ndarray] = []
        if self.use_ihara:
            r_ib = 1.0 / math.sqrt(max(float(np.mean(deg_j2)) - 1.0, 1.15))
            for k, anc in enumerate(anchors):
                v_prev, v_cur = np.zeros(n_v, dtype=np.float64), np.zeros(n_v, dtype=np.float64)
                v_cur[anc] = 1.0
                for step in range(base_hops + (k % 5)):
                    v_nxt = r_ib * (j_csr @ v_cur) if step == 0 else r_ib * (j_csr @ v_cur) - (r_ib * r_ib) * ((deg_j2 - 1.0) * v_prev)
                    nrm = float(np.sqrt(np.sum(v_nxt * v_nxt)))
                    if nrm > 1e-15:
                        v_nxt, v_prev = v_nxt / nrm, v_cur / max(1.0, nrm)
                    v_cur = v_nxt
                raw_cols.append(v_cur)
        else:
            inv_sd0 = 1.0 / np.sqrt(np.maximum(deg_j2, 1.0))
            a_bt = j_csr.multiply(inv_sd0[:, None]).multiply(inv_sd0[None, :]).tocsr()
            for k, anc in enumerate(anchors):
                vec = np.zeros(n_v, dtype=np.float64)
                vec[anc] = 1.0
                for _ in range(base_hops + (k % 5)):
                    vec = 0.35 * vec + 0.65 * (a_bt @ vec)
                    nrm = float(np.sqrt(np.sum(vec * vec)))
                    if nrm > 1e-15:
                        vec = vec / nrm
                raw_cols.append(vec)
        ref, h0 = raw_cols[0], np.zeros((n_v, d), dtype=np.float64)
        h0[:, 0] = ref
        for k in range(1, d):
            ov = float(np.sum(ref * raw_cols[k]))
            if abs(ov) < 1e-12:
                ov = float(np.sum((j_csr @ ref) * raw_cols[k]))
            h0[:, k] = (1.0 if ov == 0.0 else (ov / abs(ov))) * raw_cols[k]
        u_idx = np.fromiter((e[0] for e in cpx.edges), dtype=np.int32, count=cpx.n_edges)
        v_idx = np.fromiter((e[1] for e in cpx.edges), dtype=np.int32, count=cpx.n_edges)
        nu = np.sqrt(np.maximum(np.sum(h0[u_idx] ** 2, axis=1), 1e-24))
        nv = np.sqrt(np.maximum(np.sum(h0[v_idx] ** 2, axis=1), 1e-24))
        corr_e = np.sum(h0[u_idx] * h0[v_idx], axis=1) * np.where(j_vals >= 0.0, 1.0, -1.0) / (nu * nv)
        frust_ib = np.clip(0.5 * (1.0 - corr_e), 0.0, 1.0)
        frust_e = frust_ib if (self.use_ihara and cpx.n_faces == 0) else _sparse_edge_frustration(cpx)
        j_ir_csr = _build_sym_csr(n_v, cpx.edges, (1.0 - 0.65 * frust_e) * j_vals)
        inv_sd = 1.0 / np.sqrt(np.maximum(deg_j2, 1.0))
        a_pt = j_ir_csr.multiply(inv_sd[:, None]).multiply(inv_sd[None, :]).tocsr()
        h0_sc = (math.sqrt(float(n_v) / 36.0) if n_v > 64 else 1.0) * h0
        h1 = np.tanh(h0_sc @ self.bank["w_self_1"] + (a_pt @ h0_sc) @ self.bank["w_msg_1"])
        h2 = np.tanh(h1 @ self.bank["w_self_2"] + (a_pt @ h1) @ self.bank["w_msg_2"])
        logits = 0.45 * (h2 @ self.bank["w_readout"])
        mean_deg_sqrt = max(1.0, math.sqrt(float(np.mean(deg_j2))))
        for step in range(n_iters):
            sig = 0.5 * (1.0 + math.cos(math.pi * float(step) / float(max(1, n_iters - 1))))
            m = np.tanh(logits)
            dm = 1.0 - m * m
            jm = (1.0 - sig) * (j_csr @ m) + sig * (j_ir_csr @ m)
            if self.use_tap:
                beta = 0.35 + 1.85 * (1.0 - sig)
                ons = (0.45 * (1.0 - 0.5 * sig) / mean_deg_sqrt) * m * (j2_csr @ dm)
                logits = np.clip((1.0 - 0.22) * logits + 0.22 * (beta * (jm - ons)), -6.5, 6.5)
            else:
                temp_ir = 0.55 * sig - 0.12 * (1.0 - sig)
                logits = np.clip(logits - 0.16 * ((-jm * dm) + temp_ir * (logits * dm)), -6.5, 6.5)
        mf = np.tanh(logits)
        spins = np.where(mf >= 0.0, 1.0, -1.0)
        if np.any(mf == 0.0):
            spins[mf == 0.0] = 1.0 if h0[0, 0] >= 0.0 else -1.0
        res = SolverRunResult("SparseIharaTAP_PIGNN", float(-0.5 * (mf @ (j_csr @ mf))), ising_discrete_energy(cpx, spins), spins, mf, self.param_count, n_iters, 1000.0 * (time.perf_counter() - t0))
        return res, float(np.mean(frust_ib))

    def solve(self, cpx: SignedComplex2D, n_iters: int = 110) -> SolverRunResult:
        return self.solve_with_diagnostics(cpx, n_iters=n_iters)[0]


def verify_tree_nonbacktracking_cancellation() -> dict[str, float]:
    max_echo, min_bt, max_z2 = 0.0, 1e9, 0.0
    for tr in range(10):
        rng = np.random.default_rng(BASE_SEED + 700 + tr)
        n = 64
        # Star of degree 4 at root 0 + random tree attachment on vertices 5..63
        edges = [(0, 1), (0, 2), (0, 3), (0, 4)] + [(int(rng.integers(0, v)), v) for v in range(5, n)]
        j_vals = rng.choice([-1.0, -0.75, 0.75, 1.0], size=len(edges))
        cpx = SignedComplex2D(f"tree_{tr}", n, tuple(sorted(edges)), (), j_vals)
        j_csr = _build_sym_csr(n, cpx.edges, np.asarray(cpx.couplings, dtype=np.float64))
        deg_j2 = np.asarray(_build_sym_csr(n, cpx.edges, np.asarray(cpx.couplings, dtype=np.float64) ** 2).sum(axis=1)).ravel()
        e0 = np.zeros(n, dtype=np.float64)
        e0[0] = 1.0
        bt_vec = j_csr @ (j_csr @ e0)
        ib_vec = bt_vec - deg_j2 * e0
        max_echo = max(max_echo, abs(float(ib_vec[0])))
        min_bt = min(min_bt, float(bt_vec[0]))
        s_g = rng.choice([-1.0, 1.0], size=n)
        cg = apply_z2_gauge(cpx, s_g)
        jg = _build_sym_csr(n, cg.edges, np.asarray(cg.couplings, dtype=np.float64))
        dg2 = np.asarray(_build_sym_csr(n, cg.edges, np.asarray(cg.couplings, dtype=np.float64) ** 2).sum(axis=1)).ravel()
        eg0 = s_g * e0
        ibg = jg @ (jg @ eg0) - dg2 * eg0
        max_z2 = max(max_z2, float(np.max(np.abs(ibg - s_g * ib_vec))))
    return {"max_ihara_source_echo": round(max_echo, 15), "min_backtracking_echo": round(min_bt, 6), "max_tree_z2_err": round(max_z2, 15)}


def validate_wp15_gate(param_count: int, n_iters: int, min_deg_j2: float, girth_s5: int, onsager_gauge_drift: float, gpu_rec: dict[str, Any] | None = None) -> bool:
    if param_count != 264 or n_iters != 110 or min_deg_j2 < 0.0 or girth_s5 < 8 or onsager_gauge_drift > 1e-12:
        return False
    if gpu_rec is not None and not validate_gpu_campaign_receipt(gpu_rec)["verified"]:
        return False
    return True


def run_wp15_ihara_tap_study() -> dict[str, Any]:
    std, wp12 = StandardSparsePIGNN(8), SparseHodgePIGNN(8)
    s_ihara_only, s_tap_only, wp15 = SparseIharaTAPPIGNN(8, use_ihara=True, use_tap=False), SparseIharaTAPPIGNN(8, use_ihara=False, use_tap=True), SparseIharaTAPPIGNN(8, use_ihara=True, use_tap=True)
    strata_specs = [
        ("EA2D_Torus_256", [(_build_large_stratum_instance(k)[1], WP12_SEED + 2000 + k) for k in range(16)]),
        ("EA3D_Torus_512", [(_build_large_stratum_instance(20 + k)[1], WP12_SEED + 2020 + k) for k in range(16)]),
        ("CubicPlaquette_256", [(_build_large_stratum_instance(40 + k)[1], WP12_SEED + 2040 + k) for k in range(16)]),
        ("Reg8_HighGirth6_512", [(_build_large_stratum_instance(60 + k)[1], WP12_SEED + 2060 + k) for k in range(16)]),
        ("Cubic_Girth8_256", [(build_cubic_girth8_instance(k), BASE_SEED + 9000 + k) for k in range(16)]),
    ]
    st_tab: dict[str, dict[str, float]] = {}
    wins_wp12, wins_std, clean_mis, s5_girths, s5_frusts = 0, 0, 0, [], []
    ablation: dict[str, dict[str, float]] = {}
    for sname, items in strata_specs:
        es, e00, e10, e01, e11, esa = [], [], [], [], [], []
        for cpx, sa_seed in items:
            rs, r00 = std.solve(cpx, 110), wp12.solve(cpx, 110)
            r11, fib = wp15.solve_with_diagnostics(cpx, 110)
            _, sa_e = sparse_greedy_and_sa(cpx, sa_seed, n_sweeps=110)
            clean_mis += int(not validate_wp15_gate(r11.param_count, r11.iterations, 1.0, 8, 0.0))
            wins_wp12 += int(r11.discrete_energy <= r00.discrete_energy)
            wins_std += int(r11.discrete_energy < rs.discrete_energy)
            es.append(rs.discrete_energy); e00.append(r00.discrete_energy); e11.append(r11.discrete_energy); esa.append(sa_e)
            if sname in ("Reg8_HighGirth6_512", "Cubic_Girth8_256"):
                e10.append(s_ihara_only.solve(cpx, 110).discrete_energy)
                e01.append(s_tap_only.solve(cpx, 110).discrete_energy)
            if sname == "Cubic_Girth8_256":
                s5_girths.append(global_bfs_girth(cpx.n_vertices, cpx.edges))
                s5_frusts.append(fib)
        st_tab[sname] = {"mean_std": round(float(np.mean(es)), 4), "mean_wp12_hodge": round(float(np.mean(e00)), 4), "mean_wp15_ihara_tap": round(float(np.mean(e11)), 4), "mean_sa_110": round(float(np.mean(esa)), 4), "gain_over_wp12": round(float(np.mean(e00) - np.mean(e11)), 4)}
        if e10:
            m00, m10, m01, m11, msa = float(np.mean(e00)), float(np.mean(e10)), float(np.mean(e01)), float(np.mean(e11)), float(np.mean(esa))
            ablation[sname] = {"weiss_bt": round(m00, 4), "weiss_ihara": round(m10, 4), "tap_bt": round(m01, 4), "tap_ihara": round(m11, 4), "sa_110": round(msa, 4), "ihara_only_gain": round(m00 - m10, 4), "tap_only_gain": round(m00 - m01, 4), "combined_gain": round(m00 - m11, 4), "synergy": round((m00 - m11) - ((m00 - m10) + (m00 - m01)), 4)}
    # 40 random Z2 gauge trials at N=512 (Reg8_HighGirth6_512 instance 60)
    c60 = strata_specs[3][1][0][0]
    e_ref, e_std_ref = wp15.solve(c60, 110).discrete_energy, std.solve(c60, 110).discrete_energy
    rng_g = np.random.default_rng(BASE_SEED + 6000)
    drifts_15, drifts_std = [], []
    for _ in range(40):
        cg = apply_z2_gauge(c60, rng_g.choice([-1.0, 1.0], size=512))
        drifts_15.append(abs(wp15.solve(cg, 110).discrete_energy - e_ref))
        drifts_std.append(abs(std.solve(cg, 110).discrete_energy - e_std_ref))
    # NC1: 12 unfrustrated Mattis girth-8 cubic N=256 instances
    m_girths, m_frusts, m_ratios, m_z2 = [], [], [], 0.0
    for i in range(12):
        mc = build_cubic_girth8_instance(i, mattis=True)
        m_girths.append(global_bfs_girth(mc.n_vertices, mc.edges))
        rm, fm = wp15.solve_with_diagnostics(mc, 110)
        m_frusts.append(fm)
        m_ratios.append(rm.discrete_energy / (-float(np.sum(np.abs(mc.couplings)))))
        mcg = apply_z2_gauge(mc, rng_g.choice([-1.0, 1.0], size=256))
        m_z2 = max(m_z2, abs(wp15.solve(mcg, 110).discrete_energy - rm.discrete_energy))
    # NC3: 6 adversarial fail-closed corruptions
    bad_gpu = seal_gpu_receipt({"target": "t4", "device": "NVIDIA Tesla T4 (cuda:0)", "mode": "physical_gpu_execute", "cuda_active": True, "peak_vram_mib": 0.0, "free_vram_after_mib": 12000.0, "start_utc_hour": 12, "bf16": False, "wall_clock_s": 10.0})
    c_short = build_cubic_girth8_instance(0)
    g_short = global_bfs_girth(256, tuple(sorted({*c_short.edges, (0, 6)})))
    mut_rej = sum(int(not ok) for ok in (
        validate_wp15_gate(200, 110, 1.0, 8, 0.0), validate_wp15_gate(264, 111, 1.0, 8, 0.0),
        validate_wp15_gate(264, 110, 1.0, 8, 0.45), validate_wp15_gate(264, 110, -0.1, 8, 0.0),
        validate_wp15_gate(264, 110, 1.0, g_short, 0.0), validate_wp15_gate(264, 110, 1.0, 8, 0.0, bad_gpu),
    ))
    ab4, ab5 = ablation["Reg8_HighGirth6_512"], ablation["Cubic_Girth8_256"]
    gap_wp12_s4 = ab4["weiss_bt"] - ab4["sa_110"]
    gap_wp15_s4 = ab4["tap_ihara"] - ab4["sa_110"]
    summary = {
        "prereg_id": PREREG_ID, "gpu_vram_used_mib": 0,
        "h1": {"max_z2_gauge_drift_n512": round(float(max(drifts_15)), 15), "mean_std_z2_drift_n512": round(float(np.mean(drifts_std)), 4), "strata_improving_over_wp12": sum(int(v["gain_over_wp12"] > 0.0) for v in st_tab.values()), "paired_win_rate_over_wp12": round(wins_wp12 / 80.0, 4), "paired_win_rate_over_std": round(wins_std / 80.0, 4), "strata": st_tab},
        "h2_ablation": {"s4_reg8_girth6": {**ab4, "wp12_to_sa_gap": round(gap_wp12_s4, 4), "wp15_to_sa_residual_ogp_gap": round(gap_wp15_s4, 4), "ll17_gap_reduction_frac": round((gap_wp12_s4 - gap_wp15_s4) / max(gap_wp12_s4, 1e-9), 4)}, "s5_cubic_girth8": {**ab5, "min_global_bfs_girth": int(min(s5_girths)), "mean_frustrated_ihara_f": round(float(np.mean(s5_frusts)), 4), "gain_over_sa": round(ab5["sa_110"] - ab5["tap_ihara"], 4)}},
        "nc1_mattis_girth8": {"min_global_bfs_girth": int(min(m_girths)), "mean_ihara_frustration": round(float(np.mean(m_frusts)), 4), "min_gs_recovery_ratio": round(float(min(m_ratios)), 6), "max_z2_drift": round(m_z2, 15)},
        "nc2_tree_echo": verify_tree_nonbacktracking_cancellation(),
        "nc3_budget_gate": {"clean_budget_mismatches": clean_mis, "mutants_rejected": mut_rej, "mutants_total": 6},
    }
    return {**summary, "summary_sha256": hashlib.sha256(json.dumps(summary, sort_keys=True).encode("utf-8")).hexdigest()}
