"""Pytest verification suite for pre-registered WP4b LeanFlow SDP-SOS bridge (`DSDL-WP4B-LEANFLOW-01`)."""

from __future__ import annotations

import copy
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from experiments.wp4_frustrated_ising.complex2d import SignedComplex2D, apply_z2_gauge  # noqa: E402
from experiments.wp4b_leanflow_bridge.leanflow_sdp_sos_bridge import (  # noqa: E402
    BASE_SEED,
    SENTINEL_PREFIX,
    audit_lean_source_and_output,
    build_and_verify_wp4b_bracket,
    find_lean_binary,
    make_overlapping_graph,
    render_lean4_rat_sos_certificate,
    solve_rational_sdp_sos_dual,
    verify_leanflow_two_oracle,
    verify_wp4b_bracket,
)


def _rehash(cert: dict) -> dict:
    c = copy.deepcopy(cert)
    c.pop("sha256", None)
    c["sha256"] = hashlib.sha256(json.dumps(c, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
    return c


def test_h1_100_overlapping_spin_glasses_two_sided_brackets_and_sdp_tightening() -> None:
    strata = ("K_5", "K_6", "Mobius_8", "Petersen_10")
    gains, fail_sdp, fail_cyc = [], 0, 0
    for idx in range(100):
        rng = np.random.default_rng(BASE_SEED + idx)
        cpx = make_overlapping_graph(strata[idx // 25], rng)
        cert = build_and_verify_wp4b_bracket(cpx, seed=BASE_SEED + idx)
        assert verify_wp4b_bracket(cert)["verified"] is True
        e_sdp = float(Fraction(cert["sos"]["e_sdp_sos_rational"]))
        e_cyc, e_gs, e_hod, f_hi = cert["e_cycle_packing"], cert["e_gs_exact"], cert["e_hodge"], cert["f_realnvp_hi"]
        assert e_sdp <= e_gs + 1.0e-12 and e_gs <= e_hod + 1.0e-12 and e_hod <= f_hi + 1.0e-9
        gains.append(e_sdp - e_cyc)
        e_naive = -float(np.sum(np.abs(cpx.couplings)))
        denom = max(e_gs - e_naive, 1.0e-9)
        fail_sdp += int(((e_sdp - e_naive) / denom) < 0.72)
        fail_cyc += int(((e_cyc - e_naive) / denom) < 0.72)
    assert float(np.mean(gains)) >= 0.80
    assert (fail_sdp / 100.0) <= 0.25 and (fail_cyc / 100.0) >= 0.60 and ((fail_cyc - fail_sdp) / 100.0) >= 0.35


def test_h2_and_h3_lean4_kernel_sentinel_and_snark_integrality_gap_boundary() -> None:
    for kind in ("K_3", "C_5", "K_5", "Petersen_10"):
        cpx = make_overlapping_graph(kind, None)
        cert = build_and_verify_wp4b_bracket(cpx)
        gap = cert["e_gs_exact"] - float(Fraction(cert["sos"]["e_sdp_sos_rational"]))
        assert gap >= 0.45
    if find_lean_binary() is None:
        pytest.skip("lean binary not installed in isolated sandbox; offline Fraction & sentinel tests active")
    for kind in ("K_3", "C_5", "K_5", "K_6", "Mobius_8", "Petersen_10"):
        sos = solve_rational_sdp_sos_dual(make_overlapping_graph(kind, None), denom=16)
        src = render_lean4_rat_sos_certificate(sos, thm_name=f"sos_{kind.lower()}")
        res = verify_leanflow_two_oracle(sos, src, thm_name=f"sos_{kind.lower()}")
        assert res["verified"] is True and res["fraction_oracle"] is True


def test_nc1_unfrustrated_bipartite_mattis_zero_gap_controls() -> None:
    bip_templates = [
        (8, tuple((i, i + 1) for i in range(7))),
        (8, tuple((min(i, (i + 1) % 8), max(i, (i + 1) % 8)) for i in range(8))),
        (6, tuple((i, 3 + j) for i in range(3) for j in range(3))),
        (8, tuple(sorted({(i, i + 1) for i in (0, 1, 2, 4, 5, 6)} | {(i, i + 4) for i in range(4)}))),
    ]
    for idx in range(20):
        rng = np.random.default_rng(BASE_SEED + 500 + idx)
        nv, edges = bip_templates[idx % 4]
        base = SignedComplex2D(f"Bip_{idx}", nv, edges, (), rng.choice(np.array([0.5, 1.0]), size=len(edges)))
        cpx = apply_z2_gauge(base, rng.choice(np.array([-1.0, 1.0]), size=nv))
        cert = build_and_verify_wp4b_bracket(cpx)
        assert verify_wp4b_bracket(cert)["verified"] is True
        assert abs(cert["e_gs_exact"] - (-float(np.sum(np.abs(cpx.couplings))))) <= 1.0e-12
        assert (cert["e_gs_exact"] - float(Fraction(cert["sos"]["e_sdp_sos_rational"]))) <= 0.05


def test_nc2_nc3_nc4_twelve_adversarial_mutants_and_two_oracle_disagreement() -> None:
    base_cert = build_and_verify_wp4b_bracket(make_overlapping_graph("K_5", None))
    assert verify_wp4b_bracket(base_cert)["verified"] is True

    m1 = copy.deepcopy(base_cert); m1["sos"]["e_sdp_sos_rational"] = str(Fraction(m1["sos"]["e_sdp_sos_rational"]) + Fraction(1, 512))
    m2 = copy.deepcopy(base_cert); m2["sos"]["d_pivots"][0] = "-1/32"
    m3 = copy.deepcopy(base_cert); m3["sos"]["l_lower"][1][0] = str(Fraction(m3["sos"]["l_lower"][1][0]) + Fraction(1, 8))
    m4 = copy.deepcopy(base_cert); m4["f_iv"] = [1.0, -1.0]
    m5 = copy.deepcopy(base_cert); m5["f_realnvp_hi"] = m5["e_hodge"] - 0.5; m5["f_iv"] = [m5["f_realnvp_hi"] - 0.1, m5["f_realnvp_hi"]]
    m6 = copy.deepcopy(base_cert); m6["weights"]["b_t1"][0] += 1.0e-9
    for mut in (m1, m2, m3, m4, m5, m6):
        v = verify_wp4b_bracket(_rehash(mut))
        assert v["verified"] is False and v["penalty_energy"] == 1_000_000.0

    sent = SENTINEL_PREFIX + "deadbeef"
    good_out = f"'thm' depends on axioms: [propext, Quot.sound]\n{sent}\n"
    for bad_src, bad_out, rc in [
        ("theorem thm : 1 = 1 := by sorry", good_out, 0),
        ("axiom cheat : False\ntheorem thm : 1 = 1 := rfl", good_out, 0),
        ("theorem thm : 1 = 1 := by native_decide", good_out, 0),
        ("def P : Prop := True\ntheorem thm : P := trivial", good_out, 0),
        ("theorem thm : 1 = 1 := rfl\n#exit", "'thm' does not depend on any axioms\n", 0),
        ("theorem thm : 1 = 1 := rfl", f"'thm' does not depend on any axioms\n{good_out}", 0),
    ]:
        assert audit_lean_source_and_output(bad_src, "thm", bad_out, sent, rc)["verified"] is False

    assert verify_leanflow_two_oracle(base_cert["sos"], "", mock_lean_verdict=False)["code"] == "oracle-disagreement"
    assert verify_leanflow_two_oracle(_rehash(m1)["sos"], "", mock_lean_verdict=True)["code"] == "oracle-disagreement"

    # V2C Consigne E: reject valid certificate swapped from another graph & same-name weakened Lean theorem
    k5_cpx, c5_cpx = make_overlapping_graph("K_5", None), make_overlapping_graph("C_5", None)
    c5_valid = build_and_verify_wp4b_bracket(c5_cpx)
    assert verify_wp4b_bracket(base_cert, target_cpx=k5_cpx)["verified"] is True
    swapped = verify_wp4b_bracket(c5_valid, target_cpx=k5_cpx)
    assert swapped["verified"] is False and swapped["penalty_energy"] == 1_000_000.0
    weaker_lean = "theorem sos_k5_weak : (0 : Rat) ≤ (0 : Rat) := by decide\n"
    weak_res = verify_leanflow_two_oracle(base_cert["sos"], weaker_lean, thm_name="sos_k5_weak")
    assert weak_res["verified"] is False and weak_res["code"] == "theorem-statement-mismatch"

