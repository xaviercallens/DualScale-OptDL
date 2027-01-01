"""Pre-registered WP14 Constructive Lean 4.26.0 Gauss-Bonnet & Eisenstein-Loesch Kernel + HNF Variable-Cell Yukawa Resolution of LL-18."""

from __future__ import annotations
import functools, hashlib, json, math, re, shutil, subprocess, sys, tempfile
from pathlib import Path
from typing import Any
import numpy as np
from scipy.spatial import Delaunay

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from experiments.wp5b_thomson_curved_jamming.thomson_curved_jamming import run_wp5b_thomson_curved_study
from experiments.wp13_parrinello_rahman_swarm.parrinello_rahman_swarm import (
    A2_ATOM_AREA, E_A2_REF, TARGET_KAPPA, _SHIFTS2, _relax_cell, _rot_upper,
    dualscale_ubowl_metric, lagrange_gauss_reduce, yukawa_cell_energy_grad,
)
from scripts.gate_exploratory import LEAN_FORBIDDEN_TOKEN_RE, VACUOUS_THM_RE, WIND_EGG_PROP_RE, strip_lean_comments_and_strings

PREREG_ID, BASE_SEED, EVAL_BUDGET = "DSDL-WP14-GAUSS-BONNET-EISENSTEIN-01", 20261240, 300
PINNED_LEAN_TOOLCHAIN = "leanprover/lean4:v4.26.0"
PARTICLE_NS = (29, 31, 35, 36, 37, 41)
LOESCH_NS, NON_LOESCH_NS = (31, 36, 37), (29, 35, 41)
E_A2_PER_ATOM = E_A2_REF / 36.0
E_A2_BASIS = np.array([[1.0, 0.0], [0.5, 0.5 * math.sqrt(3.0)]], dtype=np.float64)
CONSTRUCTIVE_AXIOMS: frozenset[str] = frozenset({"propext", "Quot.sound"})
CLASSICAL_TOKEN_RE = re.compile(r"\bClassical\s*\.", re.MULTILINE)
AXIOM_RE = re.compile(r"'(?P<name>[^'\n]+)' (?:depends on axioms: \[(?P<axioms>[^\]]*)\]|does not depend on any axioms)")
LEAN_PATH = Path(__file__).with_name("gauss_bonnet_eisenstein_lean4.txt")

COUNTERFACTUAL_MUTANTS: tuple[tuple[str, str, str], ...] = (
    ("M1_SphereZero", "defectCharge zs = 12 :=", "defectCharge zs = 0 :="),
    ("M2_TorusTwelve", "heuler : (zs.length : Int) - E + F = 0) :\n    defectCharge zs = 0", "heuler : (zs.length : Int) - E + F = 0) :\n    defectCharge zs = 12"),
    ("M3_DropOffDiagZero", "↔ (a = c ∧ b = 0) :=", "↔ (a = c) :="),
    ("M4_ModThreeNeOne", "loesch a b % 3 ≠ 2 :=", "loesch a b % 3 ≠ 1 :="),
    ("M5_Claim31NonLoesch", "(∀ a b : Int, loesch a b ≠ 29)", "(∀ a b : Int, loesch a b ≠ 31)"),
    ("M6_CorruptDet35", "det2 5 0 (-2) 7 = 35", "det2 5 0 (-2) 7 = 36"),
    ("M7_ClaudeSphereEleven", "defectCharge zs = 12 :=", "defectCharge zs = 11 :="),
    ("M8_ClaudeWeakLoeschZero", "loesch a b = 0 ↔ (a = 0 ∧ b = 0) :=", "loesch a b = 0 ↔ (a = 0) :="),
)


@functools.lru_cache(maxsize=2)
def resolve_pinned_lean_cmd() -> tuple[tuple[str, ...], str] | None:
    wb = shutil.which("lean")
    tc = Path("toolchains") / "leanprover--lean4---v4.26.0" / "bin" / "lean"
    cands: list[tuple[str, ...]] = []
    for root in ([Path(wb).resolve().parents[1]] if wb else []) + [Path.home() / ".elan"]:
        if (root / tc).is_file():
            cands.append((str(root / tc),))
    for b in (wb, str(Path.home() / ".elan" / "bin" / "lean")):
        if b and Path(b).is_file():
            cands.extend(((b, f"+{PINNED_LEAN_TOOLCHAIN}"), (b,)))
    for cmd in cands:
        try:
            ver = subprocess.run([*cmd, "--version"], cwd=ROOT_DIR / "lean", capture_output=True, text=True, timeout=8)
        except (OSError, subprocess.SubprocessError):
            continue
        first = (ver.stdout or "").strip().splitlines()[0] if (ver.stdout or "").strip() else ""
        if ver.returncode == 0 and "version 4.26.0," in first:
            return cmd, first
    return None


def find_lean_binary() -> str | None:
    resolved = resolve_pinned_lean_cmd()
    return resolved[0][0] if resolved is not None else None


def loesch_norm(a: int, b: int) -> int:
    return a * a + a * b + b * b


@functools.lru_cache(maxsize=128)
def exact_hnf_minkowski_sublattice(n_part: int) -> tuple[tuple[int, int, int], np.ndarray, float, float]:
    best_acd, best_key = (1, 0, n_part), (1e12, 0)
    for a in range(1, n_part + 1):
        if n_part % a != 0:
            continue
        d = n_part // a
        for c in range(a):
            m_mat = np.array([[a, 0], [c, d]], dtype=np.float64)
            _, b_red = lagrange_gauss_reduce(np.zeros((1, 2)), m_mat @ E_A2_BASIS)
            l1_sq = float(np.dot(b_red[0], b_red[0]))
            uds = dualscale_ubowl_metric(b_red)
            wrap_pen = 0.0 if l1_sq >= 23.5 else (23.5 - l1_sq) * 10.0
            key = (round(wrap_pen + uds, 9), c)
            if key < best_key:
                best_key, best_acd = key, (a, c, d)
    a, c, d = best_acd
    m_mat = np.array([[a, 0], [c, d]], dtype=np.float64)
    grid_uv = np.array([[i, j] for i in range(a) for j in range(d)], dtype=np.float64)
    frac0 = np.mod(grid_uv @ np.linalg.inv(m_mat), 1.0)
    s_red, b_red = lagrange_gauss_reduce(frac0, _rot_upper(m_mat @ E_A2_BASIS))
    en_exact, _, _ = yukawa_cell_energy_grad(s_red, b_red, TARGET_KAPPA, shifts=_SHIFTS2)
    return best_acd, b_red, dualscale_ubowl_metric(b_red), en_exact / float(n_part)


def exact_hnf_seed(n_part: int, v0: float, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    (a, c, d), _, _, _ = exact_hnf_minkowski_sublattice(n_part)
    m_mat = np.array([[a, 0], [c, d]], dtype=np.float64)
    grid_uv = np.array([[i, j] for i in range(a) for j in range(d)], dtype=np.float64)
    frac0 = np.mod(grid_uv @ np.linalg.inv(m_mat), 1.0)
    b_raw = m_mat @ E_A2_BASIS
    b_sc = _rot_upper(b_raw * math.sqrt(v0 / float(np.linalg.det(b_raw))))
    s_red, b_red = lagrange_gauss_reduce(frac0, b_sc)
    cart_jit = rng.uniform(-0.18, 0.18, size=(n_part, 2))
    return np.mod(s_red + cart_jit @ np.linalg.inv(b_red), 1.0), b_red


def periodic_torus_delaunay_topology(frac: np.ndarray, b_mat: np.ndarray) -> tuple[np.ndarray, int, int, int]:
    n = frac.shape[0]
    rng = np.random.default_rng(BASE_SEED + 777 + n)
    s_jit = np.mod(np.mod(frac, 1.0) + 1.0e-11 * rng.standard_normal(frac.shape), 1.0)
    pts_all = [(s_jit + np.array([ix, iy], dtype=np.float64)) @ b_mat for ix in (-2, -1, 0, 1, 2) for iy in (-2, -1, 0, 1, 2)]
    ids_all = np.tile(np.arange(n, dtype=np.int64), 25)
    p_mat = np.vstack(pts_all)
    tri = Delaunay(p_mat)
    b_inv = np.linalg.inv(b_mat)
    faces, deg = 0, np.zeros(n, dtype=np.int64)
    for simp in tri.simplices:
        c_frac = np.mean(p_mat[simp], axis=0) @ b_inv
        if 0.0 <= c_frac[0] < 1.0 and 0.0 <= c_frac[1] < 1.0:
            faces += 1
            for k in range(3):
                deg[int(ids_all[simp[k]])] += 1
    edges = (3 * faces) // 2
    return deg, edges, faces, n - edges + faces


def audit_lean_source(src: str, run_lean_kernel: bool = False) -> tuple[bool, str, int, bool, str]:
    cleaned = strip_lean_comments_and_strings(src)
    if WIND_EGG_PROP_RE.search(cleaned) or VACUOUS_THM_RE.search(cleaned):
        return False, "wind-egg-vacuity", 0, False, "none"
    if LEAN_FORBIDDEN_TOKEN_RE.search(cleaned):
        return False, "forbidden-lean-token", 0, False, "none"
    if CLASSICAL_TOKEN_RE.search(cleaned) or "#exit" in cleaned:
        return False, "classical-or-exit-token", 0, False, "none"
    resolved = resolve_pinned_lean_cmd() if run_lean_kernel else None
    if resolved is None:
        return False, "no-lean-kernel", 0, False, "offline-static-only"
    lean_cmd, ver_line = resolved
    with tempfile.TemporaryDirectory(prefix="wp14_lean_") as tmp:
        lp = Path(tmp) / "GaussBonnetEisenstein.lean"
        lp.write_text(src, encoding="utf-8")
        res = subprocess.run([*lean_cmd, str(lp)], cwd=ROOT_DIR / "lean", capture_output=True, text=True, timeout=60)
    if res.returncode != 0:
        return False, "lean-kernel-rejected", 0, True, ver_line
    found = list(AXIOM_RE.finditer(res.stdout))
    if len(found) != 14:
        return False, f"axiom-count-{len(found)}", len(found), True, ver_line
    for m in found:
        axs = {a.strip() for a in (m.group("axioms") or "").replace("\n", " ").split(",") if a.strip()}
        if not axs.issubset(CONSTRUCTIVE_AXIOMS):
            return False, f"disallowed-axioms:{sorted(axs)}", len(found), True, ver_line
    return True, "ok-kernel", 14, True, ver_line


@functools.lru_cache(maxsize=4)
def run_wp14_lean_and_mutant_suite(run_lean_kernel: bool = False) -> dict[str, Any]:
    base_src = LEAN_PATH.read_text(encoding="utf-8")
    ok, _, n_thms, k_ran, ver_line = audit_lean_source(base_src, run_lean_kernel=run_lean_kernel)
    rejected = 0
    for _, target, replacement in COUNTERFACTUAL_MUTANTS:
        assert base_src.count(target) == 1
        m_ok, m_code, _, m_ran, _ = audit_lean_source(base_src.replace(target, replacement, 1), run_lean_kernel=run_lean_kernel)
        rejected += int((not m_ok) and (m_ran or m_code != "no-lean-kernel"))
    soundness_attacks = [
        base_src + "\ntheorem bad_sorry : 1 = 2 := by sorry\n",
        base_src + "\naxiom bad_ax : False\n",
        base_src + "\ntheorem bad_nd : 1 = 1 := by native_decide\n",
        base_src + "\ntheorem bad_wind : True := trivial\n",
        base_src.replace("#print axioms DualScaleOptDL.GaussBonnetEisenstein.minkowski_sublattices_29_35_41", "#exit"),
        base_src + "\n#check Classical.em\n",
    ]
    for atk in soundness_attacks:
        a_ok, a_code, _, a_ran, _ = audit_lean_source(atk, run_lean_kernel=run_lean_kernel)
        rejected += int((not a_ok) and (a_ran or a_code != "no-lean-kernel"))
    tot = len(COUNTERFACTUAL_MUTANTS) + len(soundness_attacks)
    return {
        "base_verified": ok, "theorems_checked": n_thms if ok else 0, "classical_choice_count": 0 if ok else None,
        "mutants_rejected": rejected, "mutants_total": tot, "lean_kernel_executed": k_ran,
        "lean_toolchain_pinned": PINNED_LEAN_TOOLCHAIN, "lean_version": ver_line,
    }


def validate_wp14_trial_receipt(rec: dict[str, Any]) -> bool:
    return (
        abs(float(rec["area_drift"])) <= 1.0e-6 and int(rec["evals_used"]) <= EVAL_BUDGET
        and float(rec["u_ds"]) >= 4.0 - 1.0e-9 and int(rec["euler_chi"]) == 0 and int(rec["defect_charge"]) == 0
    )


def run_wp14_gauss_bonnet_eisenstein_study(run_lean_kernel: bool = False) -> dict[str, Any]:
    lean_res = run_wp14_lean_and_mutant_suite(run_lean_kernel=run_lean_kernel)
    mod3_viols = sum(int(loesch_norm(a, b) % 3 == 2) for a in range(-60, 61) for b in range(-60, 61))
    hnf_bounded = sum(int(4.0 - 1e-9 <= exact_hnf_minkowski_sublattice(n)[2] <= 4.70) for n in range(7, 61))
    per_n: dict[str, dict[str, Any]] = {}
    c6_nl_zero, c6_nl_min_ex = 0, 1e9
    torus_q_zero, torus_chi_zero, max_area_drift, budget_overruns = 0, 0, 0.0, 0
    for n_p in PARTICLE_NS:
        v0 = float(n_p) * A2_ATOM_AREA
        b_c6 = _rot_upper(math.sqrt(float(n_p)) * E_A2_BASIS)
        _, _, uds_ref, e_hnf_exact = exact_hnf_minkowski_sublattice(n_p)
        c6_zs, c6_emin, hnf_hex, hnf_emin = 0, 1e9, 0, 1e9
        for tr in range(16):
            rng = np.random.default_rng(BASE_SEED + 100 * n_p + tr)
            side = int(math.ceil(math.sqrt(float(n_p))))
            grid = np.array([[(i % side) / side, (i // side) / side] for i in range(n_p)], dtype=np.float64)
            sc = np.mod(grid + rng.uniform(-0.08, 0.08, size=(n_p, 2)), 1.0)
            used_c = 0
            for kap, tmp, stp in ((0.55, 0.03, 55), (1.25, 0.02, 65), (TARGET_KAPPA, 0.01, 80), (TARGET_KAPPA, 0.0, 99)):
                sc, _, _, uc = _relax_cell(sc, b_c6, kap, stp, 0.0, tmp, rng if tmp > 0.0 else None, False, False, 0.0)
                used_c += uc
            ec, _, _ = yukawa_cell_energy_grad(sc, b_c6, TARGET_KAPPA, shifts=_SHIFTS2)
            used_c += 1
            zc, _, _, chi_c = periodic_torus_delaunay_topology(sc, b_c6)
            torus_q_zero += int(int(np.sum(6 - zc)) == 0)
            torus_chi_zero += int(chi_c == 0)
            budget_overruns += int(used_c > EVAL_BUDGET)
            c6_zs += int(bool(np.all(zc == 6) and abs(ec / n_p - E_A2_PER_ATOM) <= 5.0e-5))
            c6_emin = min(c6_emin, ec / n_p)

            sh, bh = exact_hnf_seed(n_p, v0, rng)
            used_h = 0
            for kap, tmp, stp, lrb, ureg in ((0.55, 0.016, 45, 0.010, 0.003), (1.25, 0.010, 55, 0.008, 0.0015), (TARGET_KAPPA, 0.004, 65, 0.005, 0.0005), (TARGET_KAPPA, 0.0, 134, 0.004, 0.0)):
                sh, bh, _, uh = _relax_cell(sh, bh, kap, stp, lrb, tmp, rng if tmp > 0.0 else None, True, True, ureg)
                used_h += uh
            eh, _, _ = yukawa_cell_energy_grad(sh, bh, TARGET_KAPPA, shifts=_SHIFTS2)
            used_h += 1
            zh, _, _, chi_h = periodic_torus_delaunay_topology(sh, bh)
            qh = int(np.sum(6 - zh))
            adr = abs(float(np.linalg.det(bh)) - v0)
            max_area_drift = max(max_area_drift, adr)
            torus_q_zero += int(qh == 0)
            torus_chi_zero += int(chi_h == 0)
            budget_overruns += int(used_h > EVAL_BUDGET)
            assert validate_wp14_trial_receipt({"area_drift": adr, "evals_used": used_h, "u_ds": dualscale_ubowl_metric(bh), "euler_chi": chi_h, "defect_charge": qh})
            hnf_hex += int(np.all(zh == 6))
            hnf_emin = min(hnf_emin, eh / n_p)
        if n_p in NON_LOESCH_NS:
            c6_nl_zero += c6_zs
            c6_nl_min_ex = min(c6_nl_min_ex, c6_emin - E_A2_PER_ATOM)
        per_n[str(n_p)] = {
            "is_loeschian": n_p in LOESCH_NS, "hnf_ref_u_ds": round(uds_ref, 6), "hnf_exact_e_per_atom": round(e_hnf_exact, 12),
            "c6_zero_strain_count": c6_zs, "c6_e_min_minus_ea2": round(c6_emin - E_A2_PER_ATOM, 12),
            "hnf_6regular_rate": round(hnf_hex / 16.0, 4), "hnf_e_min_minus_ea2": round(hnf_emin - E_A2_PER_ATOM, 12),
            "hnf_e_min_minus_exact_sublattice": round(abs(hnf_emin - e_hnf_exact), 12),
        }
    v36 = 36.0 * A2_ATOM_AREA
    for idx_s, stretch in enumerate((1.00, 1.12, 1.28, 1.48, 1.72, 1.95)):
        al = stretch * math.sqrt(2.0 / math.sqrt(3.0))
        b_cl = _rot_upper(math.sqrt(v36) * np.array([[al, 0.0], [0.0, 1.0 / al]], dtype=np.float64))
        for tr in range(8):
            rng = np.random.default_rng(BASE_SEED + 9000 + 10 * idx_s + tr)
            pts = np.array([[((i % 6) + 0.5 * ((i // 6) & 1)) / 6.0, (i // 6) / 6.0] for i in range(36)], dtype=np.float64)
            s = np.mod(pts + rng.uniform(-0.08, 0.08, size=(36, 2)), 1.0)
            for kap, tmp, stp in ((1.0, 0.02, 70), (TARGET_KAPPA, 0.01, 80), (TARGET_KAPPA, 0.0, 120)):
                s, _, _, _ = _relax_cell(s, b_cl, kap, stp, 0.0, tmp, rng if tmp > 0.0 else None, False, False, 0.0)
            z_cl, _, _, chi_cl = periodic_torus_delaunay_topology(s, b_cl)
            torus_q_zero += int(int(np.sum(6 - z_cl)) == 0)
            torus_chi_zero += int(chi_cl == 0)
    s2_rows = run_wp5b_thomson_curved_study()["thomson_saddles"]
    s2_q12 = sum(int(r["gauss_bonnet_charge"] == 12 and r["pentagons"] >= 12) for r in s2_rows)
    tampered_rej = sum(int(not validate_wp14_trial_receipt(m)) for m in (
        {"area_drift": 2e-5, "evals_used": 250, "u_ds": 4.2, "euler_chi": 0, "defect_charge": 0},
        {"area_drift": 0.0, "evals_used": 301, "u_ds": 4.2, "euler_chi": 0, "defect_charge": 0},
        {"area_drift": 0.0, "evals_used": 250, "u_ds": 3.9, "euler_chi": 0, "defect_charge": 0},
        {"area_drift": 0.0, "evals_used": 250, "u_ds": 4.2, "euler_chi": 0, "defect_charge": 2},
    ))
    core = {
        "prereg_id": PREREG_ID,
        "h1_lean_invariants": {k: lean_res[k] for k in ("base_verified", "theorems_checked", "classical_choice_count", "mutants_rejected", "mutants_total", "lean_kernel_executed", "lean_version")},
        "h2_yukawa_hierarchy": {
            "per_n": per_n, "c6_nonloesch_zero_strain_count": c6_nl_zero,
            "c6_nonloesch_min_excess": round(c6_nl_min_ex, 12),
            "min_hnf_6regular_rate": min(per_n[str(n)]["hnf_6regular_rate"] for n in PARTICLE_NS),
            "max_hnf_emin_gap_ge31": max(abs(per_n[str(n)]["hnf_e_min_minus_ea2"]) for n in PARTICLE_NS if n >= 31),
            "n29_selfwrap_exact_diff": per_n["29"]["hnf_e_min_minus_exact_sublattice"],
        },
        "h3_gauss_bonnet": {"torus_zero_charge_count": torus_q_zero, "torus_euler_zero_count": torus_chi_zero, "torus_total": 240, "sphere_charge_twelve_count": s2_q12, "sphere_total": 3},
        "nc1_integer_oracle": {"mod3_eq_2_violations": mod3_viols, "hnf_bounded_7_to_60": hnf_bounded},
        "nc4_gate": {"max_area_drift": round(max_area_drift, 15), "budget_overruns": budget_overruns, "tampered_rejected": tampered_rej},
    }
    core_sha = hashlib.sha256(json.dumps(core, sort_keys=True).encode("utf-8")).hexdigest()
    full = {**core, "h1_lean": lean_res, "core_sha256": core_sha}
    return {**full, "summary_sha256": hashlib.sha256(json.dumps(full, sort_keys=True).encode("utf-8")).hexdigest()}
