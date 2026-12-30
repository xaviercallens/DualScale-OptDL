"""Pytest suite for WP9 Level-3 Pentagonal-Hypermetric SOS & Lean 4.26.0 Reflective Kernel [DSDL-WP9-HYPERMETRIC-L3-01]."""

from __future__ import annotations
from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from experiments.wp9_hypermetric_l3_sos.hypermetric_l3_sos import BASE_SEED, _canonical_hypermetric_benchmarks, _packet_for_complex, find_lean_binary, pentagonal_5clique_squares, run_adversarial_mutant_suite, run_wp9_hypermetric_study, verify_k7_elliptope_dual_ceiling, verify_wp9_l3_bracket

def test_pentagonal_5clique_identity_and_k7_dual_witness() -> None:
    sq, k7 = pentagonal_5clique_squares((0, 1, 2, 3, 4), (1, -1, 1, -1, 1)), verify_k7_elliptope_dual_ceiling()
    assert len(sq) == 2 and len(sq[0][1]) == 6 and len(sq[1][1]) == 16 and k7["strictly_feasible"] and k7["k7_dual_ceiling_exact"] == -3.5

def test_wp9_mutants_and_oracle_disagreement_fail_closed() -> None:
    import copy
    mut = run_adversarial_mutant_suite(run_lean_kernel=(find_lean_binary() is not None))
    assert mut["mutants_rejected"] == 12 and mut["mutants_total"] == 12 and mut["oracle_disagreements_rejected"] == 2
    base = _packet_for_complex(_canonical_hypermetric_benchmarks()["K_5"][0], "wp9_f_k5", BASE_SEED + 911, level=3)
    mc, mh = copy.deepcopy(base), copy.deepcopy(base)
    mc["sos_cert"]["sos_terms"][0][0] += 2; mc["sos_cert"]["sos_terms"][-1][0] = max(0, mc["sos_cert"]["sos_terms"][-1][0] - 2)
    mh["sos_cert"]["sos_terms"].append([1, [[[0, 1, 2, 3, 4], 1]]])
    assert not verify_wp9_l3_bracket(mc, False)["verified"] and not verify_wp9_l3_bracket(mh, False)["verified"]

def test_wp9_full_preregistered_study_and_determinism() -> None:
    has_lean = find_lean_binary() is not None
    r1, r2 = run_wp9_hypermetric_study(run_lean_kernel=has_lean), run_wp9_hypermetric_study(run_lean_kernel=False)
    assert r1["summary_sha256"] == r2["summary_sha256"] and r1["lean_kernel_executed"] is has_lean and r2["lean_kernel_executed"] is False
    assert r2["verification_mode"] == "static_oracle_only_no_lean_kernel"
    assert r1["h1"]["valid_two_sided_brackets"] == 100 and r1["h1"]["dominance_over_l2_count"] == 100 and r1["h1"]["mean_l3_over_l2_gain"] >= 1.20
    assert r1["h1"]["p_fail_l3"] <= 0.38 and r1["h1"]["p_fail_l2"] >= 0.78 and (r1["h1"]["p_fail_l2"] - r1["h1"]["p_fail_l3"]) >= 0.40
    assert r1["h2_lean_targets"] == {"verified": 7, "total": 7, "classical_choice_count": 0, "custom_or_sorry_axioms": 0, "oracle_disagreements": 0}
    if has_lean:
        import os
        assert r1["verification_mode"] == "lean_kernel_4.26.0" and r1["h2_benchmarks"]["total_kernel_sec"] > 0.0
        if os.environ.get("DSDL_ASSERT_HOST_TIMING") == "1":
            assert r1["h2_benchmarks"]["total_kernel_sec"] <= 28.0
    assert max(r1["h3_canonical"]["K_5"]["gap_l3"], r1["h3_canonical"]["K5_EdgePaste_8"]["gap_l3"]) <= 0.02 and r1["h3_canonical"]["K_7"]["gap_l3"] >= 0.48
    assert r1["nc1_mattis"]["verified"] == 20 and r1["nc1_mattis"]["max_gap"] <= 0.04 and r1["nc1_mattis"]["max_active_cut_weight"] == 0.0
    assert r1["nc4_max_dp_vs_bruteforce_err"] == 0.0
