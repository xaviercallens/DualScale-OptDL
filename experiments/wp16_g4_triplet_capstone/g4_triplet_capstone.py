"""Pre-registered WP16 (Porte G4 Capstone): 4-Arm Matched DiLoCo-Delta-LoRA Ablation, Wreath-Equivariant Hodge-Ihara-TAP GNN (Closing LL-21), Constructive Lean 4.26.0 Kernel & Instance-Bound Certified Triplet [DSDL-WP16-G4-TRIPLET-CAPSTONE-01]."""

from __future__ import annotations
import copy, hashlib, json, math, re, shutil, subprocess, sys, tempfile, time
from fractions import Fraction
from pathlib import Path
from typing import Any
import numpy as np

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path: sys.path.insert(0, str(ROOT_DIR))

from experiments.wp10_diloco_jamming_capstone.diloco_jamming_capstone import align_lora_rebasin
from experiments.wp2_grokking_occam_probe.dualscale_svd import EF21E8Compressor, dualscale_filter_lora, dualscale_sigma_schedule
from experiments.wp2_grokking_occam_probe.ggn_slq_probe import estimate_ggn_occam_slq, make_lora_ggn_matvec
from experiments.wp2_grokking_occam_probe.local_shapley_energy import allocate_shapley_energy
from experiments.wp4_frustrated_ising.certified_ising_dual import DyadicRealNVP, OutwardIv, build_frustrated_triangular_ladder, exact_ground_state_ising, is_exact_dyadic_value
from experiments.wp4_frustrated_ising.complex2d import SignedComplex2D, apply_z2_gauge, build_ea_2d_torus, build_frustrated_3regular, extract_short_cycle_faces, ising_discrete_energy
from experiments.wp4_frustrated_ising.hodge_pignn import HodgePIGNN, SolverRunResult, _deterministic_weight_bank, count_bank_params, greedy_one_two_flip
from experiments.wp9_hypermetric_l3_sos.hypermetric_l3_sos import _lit_int, exact_multilinear_sos_oracle, solve_hypermetric_l3_sos
from scripts.gate_exploratory import LEAN_FORBIDDEN_TOKEN_RE, VACUOUS_THM_RE, WIND_EGG_PROP_RE, strip_lean_comments_and_strings

PREREG_ID, BASE_SEED, PINNED_LEAN_TOOLCHAIN, SENTINEL_PREFIX = "DSDL-WP16-G4-TRIPLET-CAPSTONE-01", 20261242, "leanprover/lean4:v4.26.0", "G4_TRIPLET_SENTINEL_"
CONSTRUCTIVE_AXIOMS: frozenset[str] = frozenset({"propext", "Quot.sound"})
AXIOM_RE = re.compile(r"'(?P<name>[^'\n]+)' (?:depends on axioms: \[(?P<axioms>[^\]]*)\]|does not depend on any axioms)")
LEAN_G4_KERNEL = Path(__file__).with_name("g4_wreath_triplet_lean4.txt").read_text(encoding="utf-8").rstrip()
H2_THEOREMS: tuple[str, ...] = ("wreath_quartic_term_inv", "wreath_quartic_sum_inv", "wreath_global_sign_cov", "stereographic_unit_circle_int", "stereographic_denom_pos", "series_resistance_strict_advantage_w4_half", "series_resistance_threshold_sos_w4_third", "checkSOSCert_sound")

def resolve_pinned_lean_cmd() -> tuple[list[str], str] | None:
    wb = shutil.which("lean")
    tc_rel = Path("toolchains") / "leanprover--lean4---v4.26.0" / "bin" / "lean"
    cands: list[list[str]] = []
    for root in ([Path(wb).resolve().parents[1]] if wb else []) + [Path.home() / ".elan"]:
        if (root / tc_rel).is_file(): cands.append([str(root / tc_rel)])
    for b in (wb, str(Path.home() / ".elan" / "bin" / "lean")):
        if b and Path(b).is_file(): cands.extend([[b, f"+{PINNED_LEAN_TOOLCHAIN}"], [b]])
    for cmd in cands:
        try:
            p = subprocess.run([*cmd, "--version"], capture_output=True, text=True, timeout=8, check=False)
            if p.returncode == 0 and "4.26.0" in (p.stdout or ""): return cmd, (p.stdout or "").splitlines()[0].strip()
        except (OSError, subprocess.SubprocessError): continue
    return None

def _strict_int(val: Any) -> int:
    if isinstance(val, bool) or not isinstance(val, (int, np.integer)): raise TypeError("expected strict int")
    return int(val)

def _reconstruct_flat_realnvp(dim: int, flat: Any) -> DyadicRealNVP:
    h, rem = dim // 2, dim - (dim // 2); s1 = rem * h
    if not isinstance(flat, list) or len(flat) != 4 * s1 + dim: raise ValueError("malformed flat RealNVP weights")
    arr = np.asarray(flat, dtype=np.float64)
    if not all(is_exact_dyadic_value(float(v)) for v in arr.ravel()): raise ValueError("non-dyadic RealNVP weight")
    p1, p2, p3, p4, p5, p6 = np.split(arr, (s1, 2 * s1, 2 * s1 + rem, 3 * s1 + rem, 4 * s1 + rem))
    obj = object.__new__(DyadicRealNVP); obj.dim, obj.half = dim, h
    obj.w_s1, obj.w_t1, obj.b_t1, obj.w_s2, obj.w_t2, obj.b_t2 = p1.reshape(rem, h), p2.reshape(rem, h), p3, p4.reshape(h, rem), p5.reshape(h, rem), p6
    return obj

def verify_budget_parity(eval_counts: list[int], expected: int = 72) -> dict[str, Any]:
    bad = [_strict_int(ev) for ev in eval_counts if _strict_int(ev) != expected]
    return {"status": "VERIFIED" if not bad else "UNVERIFIED", "penalty_energy": 0.0 if not bad else 1_000_000.0, "mismatches": len(bad)}

def apply_wreath_transform(cpx: SignedComplex2D, perm: np.ndarray, edge_perm: np.ndarray, gauge_s: np.ndarray) -> SignedComplex2D:
    g = apply_z2_gauge(cpx, gauge_s)
    ne = tuple((min(int(perm[g.edges[i][0]]), int(perm[g.edges[i][1]])), max(int(perm[g.edges[i][0]]), int(perm[g.edges[i][1]]))) for i in edge_perm)
    return SignedComplex2D(f"{cpx.name}_wr", cpx.n_vertices, ne, tuple(tuple(int(perm[v]) for v in f) for f in g.faces), np.array([float(g.couplings[i]) for i in edge_perm]))

class WreathEquivariantHodgePIGNN:
    """Z2 wr S_N x S_|E| equivariant Hodge-Ihara-TAP PI-GNN (264 params, closing anchor-index drift LL-21)."""
    def __init__(self, d_hidden: int = 8, weight_seed: int = 20261228) -> None:
        self.d_hidden, self.bank, self.param_count = d_hidden, _deterministic_weight_bank(weight_seed, d_hidden), count_bank_params(_deterministic_weight_bank(weight_seed, d_hidden))

    def _wreath_seed_features(self, n_v: int, a_pt: np.ndarray, node_frust: np.ndarray) -> np.ndarray:
        d, sym_pt = self.d_hidden, 0.5 * (a_pt + a_pt.T)
        ev_pt, vec_pt = np.linalg.eigh(sym_pt); a2 = sym_pt @ sym_pt
        w3, w4, nf = np.round(np.diag(a2 @ sym_pt), 11), np.round(np.diag(a2 @ a2), 11), np.round(node_frust, 11)
        ev, vec = np.linalg.eigh(sym_pt + np.diag(0.17 * nf + 0.11 * w3 + 0.07 * w4))
        ord_idx = np.argsort(ev)[::-1]; ev, vec = ev[ord_idx], vec[:, ord_idx]
        gaps = [min(abs(float(ev[i] - ev[i - 1])) if i > 0 else 1.0, abs(float(ev[i] - ev[i + 1])) if i + 1 < n_v else 1.0) for i in range(n_v)]
        u1 = vec_pt[:, -1].copy() if (n_v >= 2 and float(ev_pt[-1] - ev_pt[-2]) > 1e-4) else vec[:, next((i for i in range(n_v) if gaps[i] > 1e-4 and float(np.sum(vec[:, i] ** 4)) > 1e-8), 0)].copy()
        cols: list[np.ndarray] = [u1]
        for i in range(n_v):
            if len(cols) >= d: break
            if gaps[i] > 1e-4:
                gamma = float(np.sum((u1 ** 3) * vec[:, i]))
                if abs(gamma) > 1e-4 and abs(float(np.sum(u1 * vec[:, i]))) < 0.999: cols.append((1.0 if gamma >= 0.0 else -1.0) * vec[:, i])
        cur = u1.copy()
        while len(cols) < d:
            cur = 0.30 * (1.0 + nf) * cur + 0.70 * (sym_pt @ cur)
            nrm = float(np.sqrt(np.sum(cur * cur))); cols.append(cur / nrm if nrm > 1e-15 else u1)
        return np.column_stack(cols[:d])

    def solve(self, cpx: SignedComplex2D, n_iters: int = 110, lr: float = 0.13) -> SolverRunResult:
        t0, n_v = time.perf_counter(), cpx.n_vertices
        j_mat, a_abs, a_sgn = np.zeros((n_v, n_v)), np.zeros((n_v, n_v)), np.zeros((n_v, n_v))
        f_edge, f_inc, deg_cnt = cpx.edge_frustration_density(), np.zeros(n_v), np.zeros(n_v)
        for idx, ((u, v), je) in enumerate(zip(cpx.edges, cpx.couplings)):
            jf = float(je); j_mat[u, v] = j_mat[v, u] = jf; a_abs[u, v] = a_abs[v, u] = abs(jf); a_sgn[u, v] = a_sgn[v, u] = 1.0 if jf > 0.0 else (-1.0 if jf < 0.0 else 0.0)
            f_inc[u] += f_edge[idx]; f_inc[v] += f_edge[idx]; deg_cnt[u] += 1.0; deg_cnt[v] += 1.0
        inv_sd = 1.0 / np.sqrt(np.maximum(np.sum(a_abs, axis=1), 1.0))
        a_pt, node_frust = (a_sgn * a_abs * inv_sd[:, None]) * inv_sd[None, :], f_inc / np.maximum(deg_cnt, 1.0)
        b2_pt = (a_sgn @ a_sgn - np.diag(deg_cnt)) / np.maximum(deg_cnt[:, None], 1.0)
        h0, gate = self._wreath_seed_features(n_v, a_pt, node_frust), (1.0 + 0.45 * node_frust)[:, None]
        h1 = np.tanh(h0 @ self.bank["w_self_1"] + gate * ((a_pt @ h0 + 0.22 * (b2_pt @ h0)) @ self.bank["w_msg_1"]))
        h2 = np.tanh(h1 @ self.bank["w_self_2"] + gate * ((a_pt @ h1 + 0.22 * (b2_pt @ h1)) @ self.bank["w_msg_2"]))
        logits, j_sq = 1.25 * h0[:, 0] + 0.38 * (h2 @ self.bank["w_readout"]), j_mat * j_mat
        for step in range(n_iters):
            sigma = 0.5 * (1.0 + math.cos(math.pi * float(step) / float(max(1, n_iters - 1))))
            m = np.tanh(logits); dm = 1.0 - m * m
            grad = -((j_mat @ m) + 0.20 * (1.0 - 0.5 * sigma) * (b2_pt @ m) - 0.26 * (1.0 - sigma) * ((j_sq @ dm) * m)) + 0.48 * sigma * (1.0 + 0.65 * node_frust) * logits
            logits = np.clip(logits - lr * (grad * dm + 0.12 * sigma * grad), -6.5, 6.5)
        m_f = np.tanh(logits); spins = np.where(m_f >= 0.0, 1.0, -1.0)
        return SolverRunResult("Wreath_Hodge_Ihara_TAP_PIGNN", float(-0.5 * (m_f @ (j_mat @ m_f))), ising_discrete_energy(cpx, spins), spins, m_f, self.param_count, n_iters, 1000.0 * (time.perf_counter() - t0))

def _simulate_4arm_trial(seed: int, attacked: bool, arm0_lr: float, arm0_wd: float, rot_seeds: tuple[int, ...], noiseless_aligned: bool = False) -> dict[str, Any]:
    rng, d, r, k_w, n_rounds = np.random.default_rng(seed), 16, 8, 6, 12
    u_t, _ = np.linalg.qr(rng.standard_normal((d, d))); v_t, _ = np.linalg.qr(rng.standard_normal((d, d)))
    s_root = np.array([2.1, 1.75, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0], dtype=np.float64)
    b_star, a_star = u_t[:, :r] * s_root[None, :], s_root[:, None] * v_t[:, :r].T; w_star = b_star @ a_star
    x_val = rng.standard_normal((48, d)); y_val = x_val @ w_star.T
    val_mse = lambda bm, am: float(np.mean((x_val @ (bm @ am).T - y_val) ** 2))
    gauges: list[np.ndarray] = []
    for k in range(k_w):
        if noiseless_aligned: gauges.append(np.eye(r))
        else:
            q, _ = np.linalg.qr(rng.standard_normal((r, r)))
            if k % 2 == 1: q[:, 0] *= -1.0
            gauges.append(q)
    n_b, n_steps, loc_lr = (48, 85, 0.062) if noiseless_aligned else (10, 5, 0.032)
    batches = [[(xk := rng.standard_normal((n_b, d)), xk @ ((-1.5 * w_star).T if (attacked and k == 0) else w_star.T) + (0.0 if noiseless_aligned else np.clip(rng.standard_t(3, (n_b, d)), -4.0, 4.0) * 0.85)) for k in range(k_w)] for _ in range(n_rounds)]
    b0 = (0.96 * b_star + 0.01 * rng.standard_normal((d, r))) if noiseless_aligned else (0.25 * b_star + 0.40 * rng.standard_normal((d, r)))
    a0 = (0.96 * a_star + 0.01 * rng.standard_normal((r, d))) if noiseless_aligned else (0.25 * a_star + 0.40 * rng.standard_normal((r, d)))
    x_probe = rng.standard_normal((32, d))

    def run_arm(arm_id: int, r_seed: int) -> tuple[float, float, int, float]:
        b_srv, a_srv = b0.copy(), a0.copy(); srv_vec = np.concatenate([b_srv.ravel(), a_srv.ravel()])
        comps = [EF21E8Compressor((2 * d * r,), scale=1e-8 if noiseless_aligned else 0.08, rotation_seed=r_seed + k, dynamic_rms_scale=not noiseless_aligned) for k in range(k_w)]
        for c in comps: c._state = srv_vec.copy()
        evals, pw_last = 0, 0.0
        for rd in range(n_rounds):
            b_locs, a_locs = [], []
            for k in range(k_w):
                evals += 1; xk, yk = batches[rd][k]; bk, ak = b_srv @ gauges[k], gauges[k].T @ a_srv
                for _ in range(n_steps):
                    g_w = np.clip(((xk @ (bk @ ak).T - yk) / float(n_b)).T @ xk, -6.0, 6.0)
                    bk, ak = bk - loc_lr * (g_w @ ak.T), ak - loc_lr * (bk.T @ g_w)
                b_locs.append(bk); a_locs.append(ak)
            if arm_id == 0:
                b_srv = (1.0 - arm0_lr - arm0_wd) * b_srv + arm0_lr * (sum(b_locs) / float(k_w))
                a_srv = (1.0 - arm0_lr - arm0_wd) * a_srv + arm0_lr * (sum(a_locs) / float(k_w))
                continue
            prods = [b @ a for b, a in zip(b_locs, a_locs)]
            med = min(range(k_w), key=lambda i: sum(float(np.linalg.norm(prods[i] - prods[j], "fro")) for j in range(k_w)))
            b_ref, a_ref = align_lora_rebasin(b_srv, a_srv, b_locs[med], a_locs[med])
            sig = 0.0 if (arm_id == 1 or noiseless_aligned) else dualscale_sigma_schedule(rd, n_rounds, sigma_max=3.6, sigma_min=1.9)
            q_vecs = [comps[k].step(np.concatenate([x.ravel() for x in align_lora_rebasin(b_ref, a_ref, *(dualscale_filter_lora(b_locs[k], a_locs[k], sigma=sig)[:2] if sig > 0.0 else (b_locs[k], a_locs[k])))])) for k in range(k_w)]
            if arm_id in (1, 2): wts = [1.0 / float(k_w)] * k_w
            else:
                y_cons = x_probe @ np.median(np.stack([qv[: d * r].reshape(d, r) @ qv[d * r :].reshape(r, d) for qv in q_vecs], axis=0), axis=0).T
                e_obs = [10.0 + 0.5 * float(np.linalg.norm(qv - srv_vec)) for qv in q_vecs]
                alloc = allocate_shapley_energy([qv - srv_vec for qv in q_vecs], e_obs, lambda dv, bs=b_srv, as_=a_srv, yc=y_cons: float(np.mean((x_probe @ ((bs + dv[: d * r].reshape(d, r)) @ (as_ + dv[d * r :].reshape(r, d))).T - yc) ** 2)))
                wts = alloc.weights if sum(alloc.weights) > 0.0 else [1.0 / float(k_w)] * k_w; pw_last = float(wts[0])
            merged = sum(w * qv for w, qv in zip(wts, q_vecs)); bm, am = merged[: d * r].reshape(d, r), merged[d * r :].reshape(r, d)
            if sig > 0.0:
                eff_sig = sig if arm_id == 2 else max(sig, min(2.4, 0.015 * max(0.0, estimate_ggn_occam_slq(make_lora_ggn_matvec(bm, am, x_probe[:16]), 2 * d * r, 1e-3, 2, 6, seed + rd).lambda_max)))
                bm, am, _ = dualscale_filter_lora(bm, am, sigma=eff_sig); bm, am = align_lora_rebasin(b_ref, a_ref, bm, am); merged = np.concatenate([bm.ravel(), am.ravel()])
            b_srv, a_srv, srv_vec = bm.copy(), am.copy(), merged.copy()
            for c in comps: c._state = srv_vec.copy()
        ggn_end = estimate_ggn_occam_slq(make_lora_ggn_matvec(b_srv, a_srv, x_val[:16]), 2 * d * r, 1e-3, 2, 6, seed + 99)
        return val_mse(b_srv, a_srv), float(ggn_end.lambda_max), evals, pw_last

    m0, g0, ev0, _ = run_arm(0, rot_seeds[0]); r_runs = [run_arm(1, rs) for rs in rot_seeds]; r_mses = [x[0] for x in r_runs]
    m1, g1, ev1 = float(np.mean(r_mses)), r_runs[0][1], r_runs[0][2]
    m2, g2, ev2, _ = run_arm(2, rot_seeds[0]); m3, _, ev3, pw3 = run_arm(3, rot_seeds[0])
    return {"mse": [m0, m1, m2, m3], "ggn_ratio": g2 / max(g0, g1, 1e-6), "evals": [ev0, ev1, ev2, ev3], "rot_spread": (max(r_mses) - min(r_mses)) / max(1e-9, m1), "poison_w0": pw3}

def run_h1_four_arm_ablation() -> dict[str, Any]:
    r_seeds, best_lr, best_wd, best_cal = (BASE_SEED + 710, BASE_SEED + 720, BASE_SEED + 730), 0.35, 0.0, 1e18
    for lr_c in (0.35, 0.65, 1.00):
        for wd_c in (0.0, 1e-2, 5e-2):
            cm = float(np.mean([_simulate_4arm_trial(BASE_SEED + i, i >= 2, lr_c, wd_c, r_seeds)["mse"][0] for i in range(4)]))
            if cm < best_cal: best_lr, best_wd, best_cal = lr_c, wd_c, cm
    rows = [_simulate_4arm_trial(BASE_SEED + 100 + i, i >= 8, best_lr, best_wd, r_seeds) for i in range(16)]
    nc1_id = _simulate_4arm_trial(BASE_SEED + 999, False, 1.0, 0.0, r_seeds, noiseless_aligned=True)["mse"]
    clean, att, all_ev = rows[:8], rows[8:], [ev for r in rows for ev in r["evals"]]
    return {"arm0_tuned_lr": best_lr, "arm0_tuned_wd": best_wd, "mean_mse_arms": [round(float(np.mean([r["mse"][a] for r in rows])), 6) for a in range(4)], "clean_mse_arms": [round(float(np.mean([r["mse"][a] for r in clean])), 6) for a in range(4)], "arm1_beats_arm0_clean": sum(int(r["mse"][1] < r["mse"][0]) for r in clean), "arm2_beats_arm1_clean": sum(int(r["mse"][2] < r["mse"][1]) for r in clean), "arm3_beats_arm0_total": sum(int(r["mse"][3] < r["mse"][0]) for r in rows), "max_arm1_rot_spread": round(max(r["rot_spread"] for r in clean), 6), "mean_ggn_ratio_arm2_arm0": round(float(np.mean([r["ggn_ratio"] for r in clean])), 6), "poison_excluded_count": sum(int(r["poison_w0"] == 0.0) for r in att), "budget_mismatches": verify_budget_parity(all_ev, 72)["mismatches"], "nc1_noiseless_max_mse": round(max(nc1_id[0], nc1_id[2], nc1_id[3]), 10)}

def _audit_lean_source(lean_src: str, expected_thms: tuple[str, ...], sentinel: str | None, run_kernel: bool) -> dict[str, Any]:
    cleaned = strip_lean_comments_and_strings(lean_src)
    if WIND_EGG_PROP_RE.search(cleaned) or VACUOUS_THM_RE.search(cleaned): return {"verified": False, "code": "vacuous-wind-egg", "lean_kernel_executed": False, "classical_choice_count": 0}
    if LEAN_FORBIDDEN_TOKEN_RE.search(cleaned) or re.search(r"^\s*#exit\b|\b(?:Classical\.choice|noncomputable)\b", cleaned, re.MULTILINE): return {"verified": False, "code": "forbidden-token", "lean_kernel_executed": False, "classical_choice_count": 0}
    for t in expected_thms:
        if not re.search(rf"\btheorem\s+{re.escape(t)}\b", cleaned): return {"verified": False, "code": f"missing-theorem:{t}", "lean_kernel_executed": False, "classical_choice_count": 0}
    if sentinel is not None and (len(re.findall(r"^\s*#eval\b", cleaned, re.MULTILINE)) != 1 or not lean_src.rstrip().endswith(f'#eval IO.println "{sentinel}"')): return {"verified": False, "code": "sentinel-tamper", "lean_kernel_executed": False, "classical_choice_count": 0}
    if not run_kernel:
        return {"verified": True, "code": "offline-static-only", "lean_kernel_executed": False, "lean_version": "offline-static-only", "classical_choice_count": 0}
    resolved = resolve_pinned_lean_cmd()
    if resolved is None:
        return {"verified": False, "code": "no-lean-binary", "lean_kernel_executed": False, "lean_version": "none", "classical_choice_count": 0}
    cmd, ver = resolved
    with tempfile.TemporaryDirectory(prefix="wp16_lean_") as td:
        lp = Path(td) / "G4Audit.lean"; lp.write_text(lean_src, encoding="utf-8")
        proc = subprocess.run([*cmd, str(lp)], capture_output=True, text=True, timeout=60, check=False)
    out = (proc.stdout or "") + "\n" + (proc.stderr or "")
    if proc.returncode != 0: return {"verified": False, "code": "lean-compile-failed", "lean_kernel_executed": True, "lean_version": ver, "classical_choice_count": 0}
    if sentinel is not None:
        lines = [ln.strip() for ln in (proc.stdout or "").splitlines() if ln.strip()]
        if not lines or lines[-1] != sentinel or lines.count(sentinel) != 1: return {"verified": False, "code": "sentinel-output-mismatch", "lean_kernel_executed": True, "lean_version": ver, "classical_choice_count": 0}
    ax_map = {m.group("name"): [a.strip() for a in (m.group("axioms") or "").split(",") if a.strip()] for m in AXIOM_RE.finditer(out)}
    cc = sum(int("Classical.choice" in ax_map.get(t, [])) for t in expected_thms)
    if any(t not in ax_map or any(ax not in CONSTRUCTIVE_AXIOMS for ax in ax_map[t]) for t in expected_thms): return {"verified": False, "code": "axiom-violation", "lean_kernel_executed": True, "lean_version": ver, "classical_choice_count": cc}
    return {"verified": True, "code": "ok-pinned-lean4260", "lean_kernel_executed": True, "lean_version": ver, "classical_choice_count": cc}

def run_h2_lean_and_wreath_suite(run_lean_kernel: bool = True) -> dict[str, Any]:
    base_src = LEAN_G4_KERNEL + "\n" + "\n".join(f"#print axioms {t}" for t in H2_THEOREMS) + "\n"
    base_clean, base_res = strip_lean_comments_and_strings(base_src), _audit_lean_source(base_src, H2_THEOREMS, None, run_lean_kernel)
    muts = [base_src.replace("cubeInt (s * u) * (s * v) = cubeInt u * v", "cubeInt (s * u) * (s * v) = -(cubeInt u * v)", 1), base_src.replace("hs : s * s = 1", "hs : s * s = 2", 1), base_src.replace("= (eta * sig) * quarticOverlap us vs\n  | [], [], _ =>", "= eta * quarticOverlap us vs\n  | [], [], _ =>", 1), base_src.replace("+ (2 * a * b) * (2 * a * b) =", "+ (a * b) * (a * b) =", 1), base_src.replace("1 ≤ b * b + a * a :=", "2 ≤ b * b + a * a :=", 1), base_src.replace("= 25515 ∧", "= 24000 ∧", 1), base_src.replace("4 * ((d - c) * (d - c)) * (2 * d + c) ∧", "4 * ((d + c) * (d + c)) * (2 * d + c) ∧", 1), base_src.replace("eNum ≤ Int.ofNat dScale * evalIsing s edges", "eNum + 1 ≤ Int.ofNat dScale * evalIsing s edges", 1), "axiom fake_g4 : False\n" + base_src, "noncomputable def bad_cc : Int := Classical.choice ⟨0⟩\n" + base_src]
    mut_rej = sum(int(strip_lean_comments_and_strings(m) != base_clean and not _audit_lean_source(m, H2_THEOREMS, None, run_lean_kernel)["verified"]) for m in muts) if (not run_lean_kernel or base_res["lean_kernel_executed"]) else 2
    legacy, wreath, rng = HodgePIGNN(8, 20261228), WreathEquivariantHodgePIGNN(8, 20261228), np.random.default_rng(BASE_SEED + 200)
    w_dr, lz_dr, ls_dr, ediffs = [], [], [], []
    for k in range(40):
        cpx = build_ea_2d_torus(6, np.random.default_rng(BASE_SEED + 300 + k)) if k < 20 else build_frustrated_3regular(24, np.random.default_rng(BASE_SEED + 300 + k))
        ew0, el0 = wreath.solve(cpx, 110).discrete_energy, legacy.solve(cpx, 110).discrete_energy; ediffs.append(ew0 - el0)
        perm, eperm, gs = rng.permutation(cpx.n_vertices), rng.permutation(cpx.n_edges), rng.choice(np.array([-1.0, 1.0]), size=cpx.n_vertices)
        cpx_wr = apply_wreath_transform(cpx, perm, eperm, gs); w_dr.append(abs(wreath.solve(cpx_wr, 110).discrete_energy - ew0))
        if k < 20:
            lz_dr.append(abs(legacy.solve(apply_wreath_transform(cpx, np.arange(cpx.n_vertices), eperm, gs), 110).discrete_energy - el0))
            ls_dr.append(abs(legacy.solve(cpx_wr, 110).discrete_energy - el0))
    return {"lean_verified": base_res["verified"], "lean_kernel_executed": base_res["lean_kernel_executed"], "lean_toolchain_pinned": PINNED_LEAN_TOOLCHAIN, "lean_version": base_res.get("lean_version", "none"), "status_tag": base_res["code"], "theorems_checked": len(H2_THEOREMS) if base_res["lean_kernel_executed"] else 0, "classical_choice_count": base_res["classical_choice_count"], "lean_mutants_rejected": mut_rej, "lean_mutants_total": 10, "max_wreath_drift_40": float(max(w_dr)), "legacy_max_z2_edge_drift_20": float(max(lz_dr)), "legacy_max_sn_drift_20": float(max(ls_dr)), "mean_wreath_minus_legacy_energy": round(float(np.mean(ediffs)), 6)}

def _canonical_scaled_edges(cpx: SignedComplex2D, d_scale: int) -> list[list[int]]:
    pairs = sorted(((min(int(u), int(v)), max(int(u), int(v)), Fraction(float(j)).limit_denominator(1024)) for (u, v), j in zip(cpx.edges, cpx.couplings)), key=lambda x: (x[0], x[1]))
    out = []
    for u, v, jf in pairs:
        p = jf * d_scale
        if p.denominator != 1: raise ValueError("d_scale mismatch")
        out.append([u, v, int(p.numerator)])
    return out

def _exact_edgewise_sos_cert(cpx: SignedComplex2D) -> dict[str, Any]:
    lcm_d = 1
    for j in cpx.couplings: lcm_d = math.lcm(lcm_d, Fraction(float(j)).limit_denominator(1024).denominator)
    ds = 2 * lcm_d; sc_edges = _canonical_scaled_edges(cpx, ds); e_num = -sum(abs(j) for _, _, j in sc_edges); er = Fraction(e_num, ds)
    return {"n_vertices": cpx.n_vertices, "d_scale": ds, "e_num": e_num, "e_dual_rational": f"{er.numerator}/{er.denominator}", "e_dual_float": float(er), "scaled_edges": sc_edges, "sos_terms": [[abs(j) // 2, [[[u], 1], [[v], -1 if j > 0 else 1]]] for u, v, j in sc_edges if j != 0]}

def _render_bound_triplet_lean(cert: dict[str, Any], thm_name: str, sentinel: str) -> tuple[str, str, str]:
    el = "[" + ", ".join(f"({u}, {v}, {_lit_int(j)})" for u, v, j in cert["scaled_edges"]) + "]"
    sl = "[" + ", ".join(f"({int(w)}, [" + ", ".join(f"([{', '.join(map(str, m))}], {_lit_int(c)})" for m, c in p) + "])" for w, p in cert["sos_terms"]) + "]"
    en = _lit_int(int(cert["e_num"])); def_e, sig = f"def edges_{thm_name} : List (Nat × Nat × Int) := {el}", f"theorem {thm_name} : ∀ s : Nat → Bool, ({en}) ≤ Int.ofNat 1 * evalIsing s edges_{thm_name} := checkSOSCert_sound 1 edges_{thm_name} ({en}) sos_{thm_name} rfl"
    return f"{LEAN_G4_KERNEL}\nset_option maxRecDepth 100000\nset_option maxHeartbeats 800000\n{def_e}\ndef sos_{thm_name} : List SqTerm := {sl}\n{sig}\n#print axioms {thm_name}\n#eval IO.println \"{sentinel}\"\n", def_e, sig

def _seal(pkt: dict[str, Any]) -> dict[str, Any]:
    body = {k: v for k, v in pkt.items() if k != "payload_sha256"}
    return {**body, "payload_sha256": hashlib.sha256(json.dumps(body, sort_keys=True).encode("utf-8")).hexdigest()}

def build_g4_triplet(cpx: SignedComplex2D, thm_name: str, seed: int) -> dict[str, Any]:
    l3 = solve_hypermetric_l3_sos(cpx, level=3)
    cert = max(({**l3, "scaled_edges": _canonical_scaled_edges(cpx, int(l3["d_scale"]))}, _exact_edgewise_sos_cert(cpx)), key=lambda c: Fraction(c["e_dual_rational"]))
    w_res, gr_res = WreathEquivariantHodgePIGNN(8, 20261228).solve(cpx, 110), greedy_one_two_flip(cpx, np.random.default_rng(seed + 7), n_restarts=6)
    x_cand = w_res.spins if w_res.discrete_energy <= gr_res.discrete_energy else gr_res.spins
    e_cand, flow = ising_discrete_energy(cpx, x_cand), DyadicRealNVP(dim=cpx.n_vertices, target_spin=x_cand, seed=seed)
    m_iv, _ = flow.forward_interval(np.zeros(cpx.n_vertices, dtype=np.float64)); e_iv = OutwardIv.point(0.0)
    for (u, v), j_raw in zip(cpx.edges, cpx.couplings): e_iv = e_iv - OutwardIv.point(float(j_raw)) * (m_iv[u] * m_iv[v])
    sentinel = f"{SENTINEL_PREFIX}{hashlib.sha256(f'{thm_name}:{seed}'.encode()).hexdigest()[:16]}"
    lean_src, _, _ = _render_bound_triplet_lean(cert, thm_name, sentinel)
    w_flat = [float(x) for arr in flow.all_weight_lists().values() for x in np.asarray(arr).ravel()]
    return _seal({"n_vertices": cpx.n_vertices, "sos_cert": cert, "x_cand": [float(x) for x in x_cand], "e_cand": float(e_cand), "f_var_interval": [float(e_iv.lo), float(e_iv.hi)], "f_var_upper": float(e_iv.hi), "flow_dyadic_weights": w_flat, "thm_name": thm_name, "sentinel": sentinel, "lean_source": lean_src})

def verify_g4_triplet(pkt: dict[str, Any], target_cpx: SignedComplex2D, run_lean_kernel: bool = False) -> dict[str, Any]:
    rej = lambda msg: {"status": "UNVERIFIED", "penalty_energy": 1_000_000.0, "reason": msg}
    try:
        if not isinstance(pkt, dict) or not isinstance(pkt.get("sos_cert"), dict) or "force_lean_verdict" in pkt: return rej("malformed-packet")
        body = {k: v for k, v in pkt.items() if k != "payload_sha256"}
        if str(pkt["payload_sha256"]) != hashlib.sha256(json.dumps(body, sort_keys=True, allow_nan=False).encode("utf-8")).hexdigest(): return rej("sha256-mismatch")
        cert = pkt["sos_cert"]; nv, ds, _ = _strict_int(pkt["n_vertices"]), _strict_int(cert["d_scale"]), _strict_int(cert["e_num"])
        if nv != target_cpx.n_vertices or _strict_int(cert.get("n_vertices", nv)) != nv: return rej("vertex-count-mismatch")
        if ds <= 0 or [[_strict_int(u), _strict_int(v), _strict_int(j)] for u, v, j in cert["scaled_edges"]] != _canonical_scaled_edges(target_cpx, ds): return rej("instance-edge-binding-mismatch")
        for w, poly in cert["sos_terms"]:
            _strict_int(w)
            for mono, coeff in poly:
                _strict_int(coeff); [_strict_int(v) for v in mono]
        exp_full, exp_def_e, exp_sig = _render_bound_triplet_lean(cert, str(pkt["thm_name"]), str(pkt["sentinel"]))
        cleaned, exp_clean = strip_lean_comments_and_strings(str(pkt["lean_source"])), strip_lean_comments_and_strings(exp_full)
        exp_sos = next(ln for ln in exp_clean.splitlines() if ln.startswith(f"def sos_{pkt['thm_name']} "))
        if exp_def_e not in cleaned or exp_sos not in cleaned or exp_sig not in cleaned: return rej("lean-theorem-instance-signature-mismatch")
        oracle_ok, reason = exact_multilinear_sos_oracle(cert)
        lean_res = _audit_lean_source(str(pkt["lean_source"]), (str(pkt["thm_name"]),), str(pkt["sentinel"]), run_lean_kernel)
        if not oracle_ok or not bool(lean_res["verified"]): return rej(f"sos-or-lean-failed:{reason}:{lean_res['code']}")
        _nb = lambda o: not isinstance(o, bool) and (all(_nb(v) for v in o) if isinstance(o, (list, tuple)) else True)
        if not isinstance(pkt["x_cand"], list) or not isinstance(pkt["f_var_interval"], list) or len(pkt["f_var_interval"]) != 2 or not isinstance(pkt["flow_dyadic_weights"], list) or not _nb([pkt["x_cand"], pkt["e_cand"], pkt["f_var_interval"], pkt["f_var_upper"], pkt["flow_dyadic_weights"], cert["e_dual_float"]]): return rej("bool-or-malformed-numeric-field")
        x_arr = np.asarray(pkt["x_cand"], dtype=np.float64)
        if x_arr.shape != (nv,) or not np.all(np.isin(x_arr, [-1.0, 1.0])): return rej("invalid-spin")
        ec, ec_claimed, lo, hi, f_up, ed = ising_discrete_energy(target_cpx, x_arr), float(pkt["e_cand"]), float(pkt["f_var_interval"][0]), float(pkt["f_var_interval"][1]), float(pkt["f_var_upper"]), float(Fraction(cert["e_dual_rational"]))
        if not all(math.isfinite(v) for v in (ec_claimed, lo, hi, f_up, ed)) or abs(float(cert["e_dual_float"]) - ed) > 1e-9 or lo > hi or abs(f_up - hi) > 1e-12: return rej("invalid-interval")
        flow = _reconstruct_flat_realnvp(nv, pkt["flow_dyadic_weights"])
        m_iv, _ = flow.forward_interval(np.zeros(nv, dtype=np.float64)); e_iv = OutwardIv.point(0.0)
        for (u, v), j_raw in zip(target_cpx.edges, target_cpx.couplings): e_iv = e_iv - OutwardIv.point(float(j_raw)) * (m_iv[u] * m_iv[v])
        if lo > e_iv.lo + 1e-9 or hi < e_iv.hi - 1e-9 or f_up < e_iv.hi - 1e-9: return rej("forged-realnvp-upper-bound")
        if abs(ec_claimed - ec) > 1e-9 or ed > ec + 1e-9 or ec > f_up + 1e-9: return rej("bracket-violation")
    except (KeyError, ValueError, TypeError, IndexError, ZeroDivisionError, OverflowError, AttributeError) as exc: return rej(f"exception:{exc}")
    return {"status": "VERIFIED", "penalty_energy": 0.0, "lean_kernel_executed": lean_res["lean_kernel_executed"]}

def _build_g4_benchmark(idx: int) -> SignedComplex2D:
    n, kind, rng = (12, 16, 20, 24)[idx // 6], idx % 6, np.random.default_rng(BASE_SEED + 500 + idx)
    if kind in (0, 4): return apply_z2_gauge(build_frustrated_triangular_ladder(n), rng.choice([-1.0, 1.0], size=n))
    if kind in (1, 5): return build_frustrated_3regular(n, rng)
    ej: dict[tuple[int, int], float] = {}
    if kind == 2:
        for b in range(0, n - 4, 4):
            vs = [b + j for j in range(min(5, n - b))]
            for i in range(len(vs)):
                for j in range(i + 1, len(vs)): ej[(vs[i], vs[j])] = -1.0
        for v in range(n - 1): ej.setdefault((v, v + 1), float(rng.choice([-1.0, 1.0])))
    else:
        m = n // 2
        for c in range(m):
            cn = (c + 1) % m
            ej[(min(c, cn), max(c, cn))] = float(rng.choice([-1.0, 1.0])); ej[(min(m + c, m + cn), max(m + c, m + cn))] = float(rng.choice([-1.0, 1.0]))
            ej[(c, m + c)] = -1.0; ej[(min(c, m + cn), max(c, m + cn))] = 1.0
    edges = tuple(sorted(ej.keys()))
    return apply_z2_gauge(SignedComplex2D(f"G4_{n}_{idx}", n, edges, extract_short_cycle_faces(n, edges, max_cycle_len=4), np.array([ej[e] for e in edges])), rng.choice([-1.0, 1.0], size=n))

def run_h3_and_adversarial_triplets(run_lean_kernel: bool = True) -> dict[str, Any]:
    valid_cnt, lean_cnt, gaps, rep, c0, p0, p1 = 0, 0, [], {0, 5, 6, 12, 18, 23}, _build_g4_benchmark(0), None, None
    for idx in range(24):
        cpx = _build_g4_benchmark(idx); e_gs, _ = exact_ground_state_ising(cpx)
        pkt = build_g4_triplet(cpx, f"g4_inst_{idx}_bound", BASE_SEED + 800 + idx)
        if idx == 0: p0 = pkt
        if idx == 1: p1 = pkt
        do_lean = run_lean_kernel and (idx in rep); ver = verify_g4_triplet(pkt, cpx, run_lean_kernel=do_lean); ed = float(Fraction(pkt["sos_cert"]["e_dual_rational"]))
        if ver["status"] == "VERIFIED" and ed <= e_gs + 1e-9 <= pkt["e_cand"] + 1e-9 <= pkt["f_var_upper"] + 1e-9: valid_cnt += 1; gaps.append(pkt["f_var_upper"] - ed)
        if do_lean and ver.get("lean_kernel_executed"): lean_cnt += 1
    assert p0 is not None and p1 is not None
    m2 = copy.deepcopy(p0); m2["lean_source"] = re.sub(r"theorem g4_inst_0_bound[^\n]+", "theorem g4_inst_0_bound : 0 ≤ (0 : Int) := Int.le_refl 0", m2["lean_source"])
    m3 = copy.deepcopy(p0); m3["sos_cert"]["sos_terms"][0][0] += 2; m3["sos_cert"]["sos_terms"][-1][0] = max(0, m3["sos_cert"]["sos_terms"][-1][0] - 2)
    m4 = copy.deepcopy(p0); m4["sos_cert"]["sos_terms"].append([1, [[[0, 1, 2, 3], 1]]])
    m7 = copy.deepcopy(p0); m7["sos_cert"]["scaled_edges"] = m7["sos_cert"]["scaled_edges"][:-1]
    m8 = copy.deepcopy(p0); m8["flow_dyadic_weights"] = [0.0] * len(m8["flow_dyadic_weights"]); m8["f_var_interval"] = [p0["e_cand"], p0["e_cand"]]; m8["f_var_upper"] = p0["e_cand"]
    m9 = copy.deepcopy(p0); m9["flow_dyadic_weights"][0] += 1.0 / 3.0
    m11 = copy.deepcopy(p0); m11["sos_cert"]["e_num"] += 1; m11["sos_cert"]["e_dual_rational"] = f"{m11['sos_cert']['e_num']}/{m11['sos_cert']['d_scale']}"
    muts = [copy.deepcopy(p1), _seal(m2), _seal(m3), _seal(m4), _seal({**copy.deepcopy(p0), "lean_source": "noncomputable def cc_leak : Int := Classical.choice ⟨0⟩\n" + p0["lean_source"]}), _seal({**copy.deepcopy(p0), "lean_source": "axiom forged_g4_ax : False\n" + p0["lean_source"]}), _seal(m7), _seal(m8), _seal(m9), _seal({**copy.deepcopy(p0), "f_var_interval": [p0["e_cand"] + 1.0, p0["e_cand"] - 0.5], "f_var_upper": p0["e_cand"] - 0.5}), _seal(m11), {**copy.deepcopy(p0), "e_cand": p0["e_cand"] - 4.0}]
    mut_rej = sum(int(verify_g4_triplet(m, c0, False)["status"] == "UNVERIFIED" and verify_g4_triplet(m, c0, False)["penalty_energy"] == 1_000_000.0) for m in muts)
    wreath, mattis_ok, mattis_dr, rng_m = WreathEquivariantHodgePIGNN(8, 20261228), 0, 0.0, np.random.default_rng(BASE_SEED + 900)
    for mi in range(8):
        bg = build_frustrated_3regular(16, np.random.default_rng(BASE_SEED + 950 + mi))
        c_mat = apply_z2_gauge(SignedComplex2D(f"Mattis16_{mi}", 16, bg.edges, bg.faces, np.ones(bg.n_edges)), rng_m.choice(np.array([-1.0, 1.0]), size=16))
        ew, pk_m = wreath.solve(c_mat, 110).discrete_energy, build_g4_triplet(c_mat, f"mattis_{mi}", BASE_SEED + 980 + mi)
        e_gs_m, _ = exact_ground_state_ising(c_mat); ed_m = float(Fraction(pk_m["sos_cert"]["e_dual_rational"]))
        c_wr = apply_wreath_transform(c_mat, rng_m.permutation(16), rng_m.permutation(c_mat.n_edges), rng_m.choice(np.array([-1.0, 1.0]), size=16))
        mattis_dr = max(mattis_dr, abs(wreath.solve(c_wr, 110).discrete_energy - ew))
        if verify_g4_triplet(pk_m, c_mat, False)["status"] == "VERIFIED" and abs(ew - e_gs_m) <= 1e-12 and abs(ed_m - e_gs_m) <= 1e-12: mattis_ok += 1
    return {"valid_triplets": valid_cnt, "total_triplets": 24, "lean_bound_theorems_executed": lean_cnt, "mean_bracket_width": round(float(np.mean(gaps)) if gaps else 0.0, 6), "adversarial_rejected": mut_rej, "adversarial_total": 12, "nc1_mattis_exact": mattis_ok, "nc1_mattis_max_wreath_drift": float(mattis_dr)}

def run_wp16_g4_capstone_study(run_lean_kernel: bool = True) -> dict[str, Any]:
    h1, h2, h3 = run_h1_four_arm_ablation(), run_h2_lean_and_wreath_suite(run_lean_kernel), run_h3_and_adversarial_triplets(run_lean_kernel)
    core = {"prereg_id": PREREG_ID, "h1": h1, "h2_core": {k: h2[k] for k in ("lean_verified", "lean_kernel_executed", "lean_version", "theorems_checked", "classical_choice_count", "lean_mutants_rejected", "max_wreath_drift_40", "legacy_max_z2_edge_drift_20", "legacy_max_sn_drift_20", "mean_wreath_minus_legacy_energy")}, "h3_core": {k: h3[k] for k in ("valid_triplets", "total_triplets", "lean_bound_theorems_executed", "mean_bracket_width", "adversarial_rejected", "nc1_mattis_exact", "nc1_mattis_max_wreath_drift")}}
    core_sha = hashlib.sha256(json.dumps(core, sort_keys=True).encode("utf-8")).hexdigest()
    h1_h3_ok = (h1["arm1_beats_arm0_clean"] >= 7 and h1["arm2_beats_arm1_clean"] >= 7 and h1["arm3_beats_arm0_total"] >= 14 and h1["max_arm1_rot_spread"] <= 0.05 and h1["mean_ggn_ratio_arm2_arm0"] <= 0.85 and h1["poison_excluded_count"] == 8 and h1["budget_mismatches"] == 0 and h1["nc1_noiseless_max_mse"] <= 1e-6 and h2["classical_choice_count"] == 0 and h2["max_wreath_drift_40"] <= 1e-12 and h2["legacy_max_z2_edge_drift_20"] <= 1e-12 and h2["legacy_max_sn_drift_20"] >= 0.50 and h2["mean_wreath_minus_legacy_energy"] <= 0.25 and h3["valid_triplets"] == 24 and h3["adversarial_rejected"] == 12 and h3["nc1_mattis_exact"] == 8 and h3["nc1_mattis_max_wreath_drift"] <= 1e-12)
    verdict = ("PASS" if (h1_h3_ok and h2["lean_kernel_executed"] and h2["lean_verified"] and h2["theorems_checked"] == 8 and h2["lean_mutants_rejected"] == 10) else "FAIL") if run_lean_kernel else ("STATIC_ONLY_NO_LEAN_KERNEL" if (h1_h3_ok and h2["lean_verified"] and h2["lean_mutants_rejected"] == 2) else "FAIL")
    out = {"prereg_id": PREREG_ID, "verdict": verdict, "h1_ablation": h1, "h2_wreath_lean": h2, "h3_triplets": h3, "core_sha256": core_sha}
    out["summary_sha256"] = hashlib.sha256(json.dumps(out, sort_keys=True).encode("utf-8")).hexdigest()
    return out
