"""Pre-registered test suite for WP7 Lasserre-Triangle Reflective Lean 4.26.0 SOS (`DSDL-WP7-LASSERRE-REFLECT-01`)."""

from __future__ import annotations
import copy, sys
from pathlib import Path
import numpy as np
import pytest

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from experiments.wp4_frustrated_ising.complex2d import SignedComplex2D
from experiments.wp7_lasserre_reflective_sos.lasserre_reflective_sos import (
    _packet_for_complex, audit_constructive_lean_source, find_lean_binary, run_wp7_campaign, verify_h2_lean4_benchmarks, verify_wp7_reflective_bracket,
)

def test_wp7_h1_h3_nc1_nc4_campaign_and_deterministic_receipt() -> None:
    s1, s2 = run_wp7_campaign(run_lean_kernel=False), run_wp7_campaign(run_lean_kernel=False)
    assert s1["deterministic_sha256"] == s2["deterministic_sha256"]
    assert s1["valid_two_sided_brackets"] == 100 and s1["dominance_count"] == 100
    assert s1["mean_lasserre_over_shor_gain"] >= 0.60
    assert s1["p_fail_lasserre"] <= 0.40 and s1["p_fail_shor"] >= 0.75 and (s1["p_fail_shor"] - s1["p_fail_lasserre"]) >= 0.35
    for g in ("K_3", "C_4_minus", "C_5", "Petersen_10"): assert s1["h3_canonical"][g]["gap_lasserre"] <= 0.03
    assert s1["h3_canonical"]["K_5"]["gap_lasserre"] >= 0.48
    assert s1["nc1_verified"] == 20 and s1["nc1_max_triangle_weight"] == 0.0 and s1["nc1_max_gap"] <= 0.04
    assert s1["nc4_max_dp_vs_bruteforce_err"] == 0.0

def test_wp7_nc2_nc3_nc4_twelve_adversarial_mutants_and_two_oracle_guard() -> None:
    c4 = SignedComplex2D("C_4_minus", 4, ((0, 1), (0, 3), (1, 2), (2, 3)), ((0, 1, 2, 3),), np.array([-1.0, 1.0, -1.0, -1.0]))
    base = _packet_for_complex(c4, "wp7_mut_c4", 20261231, use_triangles=True)
    assert verify_wp7_reflective_bracket(base, run_lean_kernel=False)["verified"] is True
    m1, m2, m3, m4, m5, m6 = [copy.deepcopy(base) for _ in range(6)]
    m1["sos_cert"]["sos_terms"].append([1, [[[0, 2], 1]]]); m2["sos_cert"]["sos_terms"][-1][1][-1][1] *= -1
    m3["sos_cert"]["sos_terms"][-1][0] = -4; m4["sos_cert"]["sos_terms"][0][0] = -1
    m5["sos_cert"]["e_num"] += 1; m5["sos_cert"]["e_dual_rational"] = f"{m5['sos_cert']['e_num']}/{m5['sos_cert']['d_scale']}"
    m6["f_var_interval"] = [base["e_best_spin"] - 1.0, base["e_best_spin"] - 0.25]
    for mut in (m1, m2, m3, m4, m5, m6):
        res = verify_wp7_reflective_bracket(mut, run_lean_kernel=False)
        assert res["verified"] is False and res["penalty_energy"] == 1_000_000.0
    src, thm, sent = base["lean_source"], base["thm_name"], base["sentinel"]
    for bad in (src.replace("rfl\n#print axioms", "by sorry\n#print axioms"), "axiom fake_ax : False\n" + src, src.replace("rfl\n#print axioms", "by native_decide\n#print axioms"),
                "theorem vac_thm : True := trivial\n" + src, src.replace("#print axioms", "#exit\n#print axioms"),
                src.replace(f'#eval IO.println "{sent}"', f'#eval IO.println "forged"\n#eval IO.println "{sent}"')):
        assert audit_constructive_lean_source(bad, thm, sent, run_kernel=False)["verified"] is False
    d1, d2 = copy.deepcopy(m5), copy.deepcopy(base); d1["force_lean_verdict"], d2["force_lean_verdict"] = True, False
    assert verify_wp7_reflective_bracket(d1, False)["code"] == "oracle-disagreement" and verify_wp7_reflective_bracket(d2, False)["code"] == "oracle-disagreement"
    # V2C Consigne F: compensated +2/-2 square-weight shift & high-degree monomial perturbation
    mc, mh = copy.deepcopy(base), copy.deepcopy(base)
    mc["sos_cert"]["sos_terms"][0][0] += 2; mc["sos_cert"]["sos_terms"][-1][0] = max(0, mc["sos_cert"]["sos_terms"][-1][0] - 2)
    mh["sos_cert"]["sos_terms"].append([1, [[[0, 1, 2, 3], 1]]])
    assert not verify_wp7_reflective_bracket(mc, False)["verified"] and not verify_wp7_reflective_bracket(mh, False)["verified"]
    mf_iv, mb_bool, mb_bind = copy.deepcopy(base), copy.deepcopy(base), copy.deepcopy(base)
    mf_iv["f_var_interval"] = [base["e_best_spin"], base["e_best_spin"]]; mf_iv["flow_dyadic_weights"] = [0.0] * len(base["flow_dyadic_weights"])
    mb_bool["sos_cert"]["n_vertices"] = True; mb_bind["lean_source"] = mb_bind["lean_source"].replace("(0, 1,", "(0, 2,", 1)
    assert all(not verify_wp7_reflective_bracket(m, False)["verified"] for m in (mf_iv, mb_bool, mb_bind))

def test_wp7_h2_live_lean4_constructive_reflective_kernel() -> None:
    import os
    assert verify_h2_lean4_benchmarks(run_lean_kernel=False)["lean_kernel_executed"] is False
    if find_lean_binary() is None: pytest.skip("Lean 4 binary not installed in isolated coach sandbox")
    s_live = verify_h2_lean4_benchmarks(run_lean_kernel=True)
    assert s_live["lean_kernel_executed"] is True and s_live["h2_reflective_verified"] == 8
    assert s_live["h2_classical_choice_count"] == 0 and s_live["h2_bad_axioms"] == 0 and s_live["lean_elapsed_sec"] > 0.0
    if os.environ.get("DSDL_ASSERT_HOST_TIMING") == "1":
        assert s_live["lean_elapsed_sec"] <= 25.0
