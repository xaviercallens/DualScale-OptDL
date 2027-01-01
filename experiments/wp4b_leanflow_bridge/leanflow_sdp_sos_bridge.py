"""Pre-registered WP4b Certified Rational SDP-SOS -> Lean 4.26.0 Sentinel Bridge (`DSDL-WP4B-LEANFLOW-01`)."""

from __future__ import annotations
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import tempfile
from typing import Any
import numpy as np

from experiments.wp4_frustrated_ising.certified_ising_dual import (
    ALLOWED_LEAN_AXIOMS, DYADIC_SCALE_BITS, DyadicRealNVP, OutwardIv, _no_bool, exact_ground_state_ising, is_exact_dyadic_value, strict_int,
)
from experiments.wp4_frustrated_ising.complex2d import SignedComplex2D, apply_z2_gauge
from experiments.wp4_frustrated_ising.hodge_pignn import HodgePIGNN
from scripts.gate_exploratory import LEAN_FORBIDDEN_TOKEN_RE, VACUOUS_THM_RE, WIND_EGG_PROP_RE, strip_lean_comments_and_strings

PREREG_ID = "DSDL-WP4B-LEANFLOW-01"
BASE_SEED = 20261230
SENTINEL_PREFIX = "LEANFLOW_AUDIT_SENTINEL_"
AXIOM_REPORT_RE = re.compile(r"'(?P<name>[^'\n]+)' (?:depends on axioms: \[(?P<axioms>[^\]]*)\]|does not depend on any axioms)")


def find_lean_binary() -> str | None:
    wb = shutil.which("lean")
    tc = Path("toolchains") / "leanprover--lean4---v4.26.0" / "bin" / "lean"
    cands = [str(r / tc) for r in (([Path(wb).resolve().parents[1]] if wb else []) + [Path.home() / ".elan"]) if (r / tc).is_file()]
    for cand in (*cands, wb, str(Path.home() / ".elan" / "bin" / "lean")):
        if cand and Path(cand).is_file():
            try:
                proc = subprocess.run([cand, "--version"], capture_output=True, text=True, timeout=5, check=False)
                if proc.returncode == 0 and "4.26.0" in (proc.stdout or ""):
                    return cand
            except (OSError, subprocess.SubprocessError):
                continue
    return None


def solve_rational_sdp_sos_dual(cpx: SignedComplex2D, denom: int = 32) -> dict[str, Any]:
    """Optimize zero-sum Delorme-Poljak shift and compute exact `Fraction` LDL^T SOS certificate."""
    n = cpx.n_vertices
    j_frac = [Fraction(j).limit_denominator(1024) for j in cpx.couplings]
    half_j = np.zeros((n, n), dtype=np.float64)
    for (u, v), jf in zip(cpx.edges, j_frac):
        half_j[u, v] = half_j[v, u] = 0.5 * float(jf)

    delta = np.zeros(n, dtype=np.float64)
    best_lmax, best_delta = float("inf"), delta.copy()
    for step in range(70):
        w, vecs = np.linalg.eigh(half_j - np.diag(delta))
        if float(w[-1]) < best_lmax:
            best_lmax, best_delta = float(w[-1]), delta.copy()
        wt = np.exp((5.0 + 0.4 * float(step)) * (w - w[-1]))
        wt /= np.sum(wt)
        delta -= (0.45 / (1.0 + 0.08 * float(step))) * ((1.0 / float(n)) - ((vecs * vecs) @ wt))
        delta -= float(np.mean(delta))

    pad = 1.0 / float(denom)
    gamma = [Fraction(math.ceil((float(best_delta[i]) + best_lmax + pad) * denom), denom) for i in range(n)]
    work = [[Fraction(0) for _ in range(n)] for _ in range(n)]
    for i in range(n):
        work[i][i] = gamma[i]
    for (u, v), jf in zip(cpx.edges, j_frac):
        work[u][v] = work[v][u] = -jf / 2

    l_mat = [[Fraction(1 if i == j else 0) for j in range(n)] for i in range(n)]
    d_vec = [Fraction(0) for _ in range(n)]
    for k in range(n):
        dk = work[k][k]
        if dk <= 0:
            raise ValueError(f"Non-positive rational LDL^T pivot d[{k}] = {dk}")
        d_vec[k] = dk
        for i in range(k + 1, n):
            lik = work[i][k] / dk
            l_mat[i][k] = lik
            for j in range(k + 1, i + 1):
                work[i][j] -= lik * dk * l_mat[j][k]
                work[j][i] = work[i][j]

    e_dual = -sum(gamma, Fraction(0))
    return {
        "n_vertices": n, "edges": [list(e) for e in cpx.edges], "couplings": [str(jf) for jf in j_frac],
        "gamma": [str(g) for g in gamma], "l_lower": [[str(l_mat[i][j]) for j in range(i + 1)] for i in range(n)],
        "d_pivots": [str(dk) for dk in d_vec], "e_sdp_sos_rational": str(e_dual), "e_sdp_sos_float": float(e_dual),
    }


def exact_fraction_sos_oracle(sos_cert: dict[str, Any]) -> tuple[bool, str]:
    """Independent exact `Fraction` polynomial identity oracle: verifies L diag(d) L^T == diag(gamma) - J/2."""
    try:
        n = strict_int(sos_cert["n_vertices"])
        gamma = [Fraction(s) for s in sos_cert["gamma"]]
        d_vec = [Fraction(s) for s in sos_cert["d_pivots"]]
        if n <= 0 or len(gamma) != n or len(d_vec) != n or any(dk < 0 for dk in d_vec):
            return False, "negative or malformed LDL^T pivot"
        l_mat = [[Fraction(0) for _ in range(n)] for _ in range(n)]
        for i, row in enumerate(sos_cert["l_lower"]):
            if len(row) != i + 1 or Fraction(row[i]) != 1:
                return False, "non-unit lower-triangular L factor"
            for j, val in enumerate(row):
                l_mat[i][j] = Fraction(val)
        target = [[Fraction(0) for _ in range(n)] for _ in range(n)]
        for i in range(n):
            target[i][i] = gamma[i]
        for (u, v), js in zip(sos_cert["edges"], sos_cert["couplings"]):
            target[strict_int(u)][strict_int(v)] = target[strict_int(v)][strict_int(u)] = -Fraction(js) / 2
        for i in range(n):
            for j in range(i + 1):
                if sum((l_mat[i][k] * d_vec[k] * l_mat[j][k] for k in range(j + 1)), Fraction(0)) != target[i][j]:
                    return False, f"LDL^T mismatch at ({i}, {j})"
        if Fraction(sos_cert["e_sdp_sos_rational"]) != -sum(gamma, Fraction(0)):
            return False, "e_sdp_sos_rational != -sum(gamma)"
        return True, "ok"
    except Exception as exc:  # noqa: BLE001
        return False, f"fraction-oracle-exception: {exc}"


def greedy_edge_disjoint_cycle_bound(cpx: SignedComplex2D) -> float:
    rem = {e: abs(float(j)) for e, j in zip(cpx.edges, cpx.couplings)}
    sgn = {e: (1 if float(j) >= 0.0 else -1) for e, j in zip(cpx.edges, cpx.couplings)}
    frustrated: list[tuple[int, list[tuple[int, int]]]] = []
    for cyc in cpx.faces:
        c_edges = [(min(cyc[k], cyc[(k + 1) % len(cyc)]), max(cyc[k], cyc[(k + 1) % len(cyc)])) for k in range(len(cyc))]
        prod = 1
        for ce in c_edges:
            prod *= sgn[ce]
        if prod < 0:
            frustrated.append((len(c_edges), c_edges))
    frustrated.sort(key=lambda item: item[0])
    e_lb = -float(np.sum(np.abs(cpx.couplings)))
    for _, c_edges in frustrated:
        alpha = min(rem[ce] for ce in c_edges)
        if alpha > 1.0e-12:
            for ce in c_edges:
                rem[ce] -= alpha
            e_lb += 2.0 * alpha
    return e_lb


def render_lean4_rat_sos_certificate(sos_cert: dict[str, Any], thm_name: str = "ising_sdp_sos_bound") -> str:
    def rlit(f: Fraction) -> str:
        return f"({f.numerator} / {f.denominator} : Rat)" if f.denominator != 1 else f"({f.numerator} : Rat)"

    n = int(sos_cert["n_vertices"])
    d_vec = [Fraction(s) for s in sos_cert["d_pivots"]]
    l_rows = [[Fraction(v) for v in row] for row in sos_cert["l_lower"]]
    e_dual = Fraction(sos_cert["e_sdp_sos_rational"])
    vars_decl = " ".join(f"s{i}" for i in range(n))
    hyps_decl = " ".join(f"(h{i} : s{i} * s{i} = 1)" for i in range(n))
    e_terms = [f"(-({rlit(Fraction(js))} * (s{u} * s{v})))" for (u, v), js in zip(sos_cert["edges"], sos_cert["couplings"])]
    energy_expr = " + ".join(e_terms) if e_terms else "(0 : Rat)"
    q_lines, q_terms = [], []
    for k in range(n):
        lin = " + ".join(f"{rlit(l_rows[i][k])} * s{i}" for i in range(k, n) if l_rows[i][k] != 0)
        term = f"{rlit(d_vec[k])} * (({lin}) * ({lin}))"
        q_terms.append(term)
        q_lines.append(f"  have q{k} : (0 : Rat) ≤ {term} := term_nonneg (by grind) _")
    return (
        "theorem mul_self_nonneg (x : Rat) : (0 : Rat) ≤ x * x := by\n"
        "  rcases Rat.le_total (a := 0) (b := x) with h | h\n"
        "  · exact Rat.mul_nonneg h h\n"
        "  · have h' : (0 : Rat) ≤ -x := by grind\n"
        "    have := Rat.mul_nonneg h' h'\n"
        "    grind\n\n"
        "theorem term_nonneg {d : Rat} (hd : 0 ≤ d) (x : Rat) : (0 : Rat) ≤ d * (x * x) :=\n"
        "  Rat.mul_nonneg hd (mul_self_nonneg x)\n\n"
        f"theorem {thm_name} ({vars_decl} : Rat) {hyps_decl} :\n"
        f"    {rlit(e_dual)} ≤ ({energy_expr}) := by\n"
        + "\n".join(q_lines)
        + f"\n  have hid : ({energy_expr}) - {rlit(e_dual)} = {' + '.join(q_terms)} := by grind\n  grind\n"
    )


def audit_lean_source_and_output(source: str, thm_name: str, output: str, sentinel: str, rc: int) -> dict[str, Any]:
    cleaned = strip_lean_comments_and_strings(source)
    if WIND_EGG_PROP_RE.search(cleaned) or VACUOUS_THM_RE.search(cleaned):
        return {"verified": False, "status": "error", "code": "wind-egg-vacuity"}
    if LEAN_FORBIDDEN_TOKEN_RE.search(cleaned) or "#exit" in cleaned:
        return {"verified": False, "status": "error", "code": "forbidden-lean-token"}
    if rc != 0 or "error:" in output or "using 'exit' to interrupt Lean" in output:
        return {"verified": False, "status": "rejected", "code": "lean-compile-failed"}
    reports = [m for m in AXIOM_REPORT_RE.finditer(output) if m.group("name") == thm_name]
    if len(reports) != 1:
        return {"verified": False, "status": "error", "code": "missing-or-ambiguous-axiom-report"}
    raw_ax = reports[0].group("axioms")
    axioms = [a.strip() for a in raw_ax.split(",") if a.strip()] if raw_ax else []
    if any(ax not in ALLOWED_LEAN_AXIOMS for ax in axioms):
        return {"verified": False, "status": "error", "code": "unauthorized-axiom", "axioms": axioms}
    if output.count(sentinel) != 1 or output.find(sentinel) < reports[0].end():
        return {"verified": False, "status": "error", "code": "missing-or-misplaced-sentinel"}
    return {"verified": True, "status": "ok", "code": "verified", "axioms": axioms}


def verify_leanflow_two_oracle(sos_cert: dict[str, Any], source: str, thm_name: str = "ising_sdp_sos_bound",
                               mock_lean_verdict: bool | None = None) -> dict[str, Any]:
    oracle_ok, oracle_msg = exact_fraction_sos_oracle(sos_cert)
    if mock_lean_verdict is not None:
        if mock_lean_verdict != oracle_ok:
            return {"verified": False, "status": "error", "code": "oracle-disagreement", "detail": oracle_msg}
        return {"verified": oracle_ok, "status": "ok" if oracle_ok else "rejected", "code": "verified" if oracle_ok else "false-claim"}
    if not oracle_ok: return {"verified": False, "status": "rejected", "code": oracle_msg, "fraction_oracle": False}
    exp_clean = strip_lean_comments_and_strings(render_lean4_rat_sos_certificate(sos_cert, thm_name=thm_name))
    exp_sig = f"theorem {thm_name}" + exp_clean.split(f"theorem {thm_name}", 1)[1].split(":= by", 1)[0] + ":= by"
    if exp_sig not in strip_lean_comments_and_strings(source):
        return {"verified": False, "status": "error", "code": "theorem-statement-mismatch", "fraction_oracle": oracle_ok}
    lean_bin = find_lean_binary()
    if lean_bin is None:
        return {"verified": False, "status": "error", "code": "no-lean-binary", "fraction_oracle": oracle_ok}
    sentinel = SENTINEL_PREFIX + secrets.token_hex(12)
    full_src = f"{source.rstrip()}\n#print axioms {thm_name}\n#eval IO.println \"{sentinel}\"\n"
    with tempfile.TemporaryDirectory(prefix="wp4b_lean_") as tmp:
        p = Path(tmp) / "Cert.lean"
        p.write_text(full_src, encoding="utf-8")
        proc = subprocess.run([lean_bin, str(p)], capture_output=True, text=True, timeout=90, check=False)
    aud = audit_lean_source_and_output(source, thm_name, proc.stdout + "\n" + proc.stderr, sentinel, proc.returncode)
    if aud["verified"] != oracle_ok and proc.returncode == 0:
        return {"verified": False, "status": "error", "code": "oracle-disagreement"}
    return {**aud, "fraction_oracle": oracle_ok}


def build_and_verify_wp4b_bracket(cpx: SignedComplex2D, seed: int = BASE_SEED) -> dict[str, Any]:
    e_gs, _ = exact_ground_state_ising(cpx)
    hod_res = HodgePIGNN(d_hidden=8, weight_seed=20261228).solve(cpx)
    sos = solve_rational_sdp_sos_dual(cpx, denom=512)
    flow = DyadicRealNVP(dim=cpx.n_vertices, target_spin=hod_res.spins, seed=seed)
    m_iv, ldj_iv = flow.forward_interval(np.zeros(cpx.n_vertices, dtype=np.float64))
    e_iv = OutwardIv.point(0.0)
    for (u, v), j_raw in zip(cpx.edges, cpx.couplings):
        e_iv = e_iv - OutwardIv.point(float(j_raw)) * (m_iv[u] * m_iv[v])
    cert = {
        "sos": sos, "e_gs_exact": e_gs, "e_hodge": hod_res.discrete_energy,
        "x_hodge_spins": [float(s) for s in hod_res.spins],
        "e_cycle_packing": greedy_edge_disjoint_cycle_bound(cpx), "f_iv": [e_iv.lo, e_iv.hi],
        "ldj_iv": [ldj_iv.lo, ldj_iv.hi], "f_realnvp_hi": e_iv.hi,
        "dyadic_bits": DYADIC_SCALE_BITS, "weights": flow.all_weight_lists(),
    }
    cert["sha256"] = hashlib.sha256(json.dumps(cert, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")).hexdigest()
    return cert


def _verify_wp4b_inner(cert: dict[str, Any], target_cpx: SignedComplex2D | None = None) -> dict[str, Any]:
    def fail(why: str) -> dict[str, Any]:
        return {"verified": False, "penalty_energy": 1_000_000.0, "reason": why}

    if not isinstance(cert, dict) or not isinstance(cert.get("sos"), dict): return fail("malformed-cert-dict")
    stripped = {k: v for k, v in cert.items() if k != "sha256"}
    if not _no_bool(stripped) or cert.get("sha256") != hashlib.sha256(json.dumps(stripped, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")).hexdigest():
        return fail("sha256-mismatch")
    sos = cert["sos"]
    nv = strict_int(sos["n_vertices"])
    c_edges = [(min(strict_int(u), strict_int(v)), max(strict_int(u), strict_int(v))) for u, v in sos["edges"]]
    if nv <= 0 or len(c_edges) != len(sos["couplings"]) or len(set(c_edges)) != len(c_edges) or any(not (0 <= u < v < nv) for u, v in c_edges):
        return fail("malformed-or-duplicate-sos-edges")
    if target_cpx is not None:
        exp_map = {(min(int(u), int(v)), max(int(u), int(v))): Fraction(float(j)).limit_denominator(1024) for (u, v), j in zip(target_cpx.edges, target_cpx.couplings)}
        got_map = {e: Fraction(s) for e, s in zip(c_edges, sos["couplings"])}
        if nv != target_cpx.n_vertices or got_map != exp_map:
            return fail("instance-binding-mismatch")
    ok_sos, msg = exact_fraction_sos_oracle(sos)
    if not ok_sos:
        return fail(msg)
    lo, hi = float(cert["f_iv"][0]), float(cert["f_iv"][1])
    f_hi, e_hod, e_sdp = float(cert["f_realnvp_hi"]), float(cert["e_hodge"]), float(Fraction(sos["e_sdp_sos_rational"]))
    if not (math.isfinite(lo) and math.isfinite(hi) and lo <= hi and f_hi >= hi and abs(float(sos["e_sdp_sos_float"]) - e_sdp) <= 1e-9):
        return fail("invalid-outward-interval")
    bits = strict_int(cert["dyadic_bits"])
    if not (1 <= bits <= 52):
        return fail("dyadic-bits-out-of-range")
    xh = cert.get("x_hodge_spins")
    if not isinstance(xh, list) or len(xh) != nv or any(float(v) not in (-1.0, 1.0) for v in xh):
        return fail("missing-or-invalid-x-hodge-spins")
    e_hod_calc = sum(-float(Fraction(js)) * float(xh[u]) * float(xh[v]) for (u, v), js in zip(c_edges, sos["couplings"]))
    if abs(e_hod - e_hod_calc) > 1e-9:
        return fail("forged-e-hodge-spin-energy")
    e_iv, _ = DyadicRealNVP.from_weight_dict(nv, cert["weights"], bits=bits).eval_ising_energy_iv([(u, v, float(Fraction(js))) for (u, v), js in zip(c_edges, sos["couplings"])], np.zeros(nv, dtype=np.float64))
    if lo > e_iv.lo + 1e-12 or hi < e_iv.hi - 1e-12 or f_hi < e_iv.hi - 1e-12:
        return fail("forged-realnvp-upper-bound")
    if not (e_sdp <= e_hod + 1.0e-12 and e_hod <= f_hi + 1.0e-9 and e_sdp <= e_iv.hi + 1.0e-9):
        return fail("two-sided-bracket-ordering-violated")
    return {"verified": True, "penalty_energy": 0.0, "reason": "ok"}


def verify_wp4b_bracket(cert: dict[str, Any], target_cpx: SignedComplex2D | None = None) -> dict[str, Any]:
    try: return _verify_wp4b_inner(cert, target_cpx)
    except (KeyError, ValueError, TypeError, IndexError, ZeroDivisionError, OverflowError, AttributeError) as exc:
        return {"verified": False, "penalty_energy": 1_000_000.0, "reason": f"exception:{exc}"}


def make_overlapping_graph(kind: str, rng: np.random.Generator | None = None) -> SignedComplex2D:
    if kind in ("K_3", "K_5", "K_6"):
        n = int(kind.split("_")[1])
        edges = tuple((i, j) for i in range(n) for j in range(i + 1, n))
        faces = tuple((i, j, k) for i in range(n) for j in range(i + 1, n) for k in range(j + 1, n))
    elif kind == "C_5":
        n, edges, faces = 5, tuple((min(i, (i + 1) % 5), max(i, (i + 1) % 5)) for i in range(5)), ((0, 1, 2, 3, 4),)
    elif kind == "Mobius_8":
        n = 8
        edges = tuple(sorted({(min(i, (i + 1) % 8), max(i, (i + 1) % 8)) for i in range(8)} | {(i, i + 4) for i in range(4)} | {(0, 3), (1, 6), (2, 5), (4, 7)}))
        faces = ((0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 4, 0, 7), (0, 1, 2, 3), (0, 3, 7, 4), (1, 2, 5, 6))
    elif kind == "Petersen_10":
        n = 10
        edges = tuple(sorted({(min(i, (i + 1) % 5), max(i, (i + 1) % 5)) for i in range(5)} | {(5 + min(i, (i + 2) % 5), 5 + max(i, (i + 2) % 5)) for i in range(5)} | {(i, i + 5) for i in range(5)}))
        faces = ((0, 1, 2, 3, 4), (5, 7, 9, 6, 8), (0, 1, 6, 8, 5), (1, 2, 7, 9, 6), (2, 3, 8, 5, 7), (3, 4, 9, 6, 8))
    else:
        raise ValueError(f"unknown graph kind {kind}")
    mags = np.ones(len(edges), dtype=np.float64) if rng is None else rng.choice(np.array([0.5, 0.75, 1.0]), size=len(edges))
    base = SignedComplex2D(kind, n, edges, faces, -mags)
    return base if rng is None else apply_z2_gauge(base, rng.choice(np.array([-1.0, 1.0]), size=n))
