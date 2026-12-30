"""Pytest suite for WP11 Level-4 Heptagonal-Hypermetric SOS & Lean 4.26.0 Reflective Kernel [DSDL-WP11-HEPTAGONAL-L4-01]."""
from __future__ import annotations
from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from experiments.wp11_heptagonal_l4_sos.heptagonal_l4_sos import find_lean_binary, heptagonal_7clique_squares, run_adversarial_mutant_suite, run_wp11_heptagonal_study, verify_k9_elliptope_dual_ceiling

def test_heptagonal_7clique_identity_and_k9_dual_witness() -> None:
    sq, k9 = heptagonal_7clique_squares((0, 1, 2, 3, 4, 5, 6), (1, -1, 1, -1, 1, -1, 1)), verify_k9_elliptope_dual_ceiling()
    assert len(sq) == 2 and len(sq[0][1]) == 8 and len(sq[1][1]) == 29 and k9["strictly_feasible"] and k9["k9_dual_ceiling_exact"] == -4.5

def test_wp11_mutants_and_oracle_disagreement_fail_closed() -> None:
    mut = run_adversarial_mutant_suite(run_lean_kernel=(find_lean_binary() is not None))
    assert mut["mutants_rejected"] == 12 and mut["mutants_total"] == 12 and mut["oracle_disagreements_rejected"] == 2

def test_wp11_full_preregistered_study_and_determinism() -> None:
    has_lean = find_lean_binary() is not None
    r1, r2 = run_wp11_heptagonal_study(run_lean_kernel=has_lean), run_wp11_heptagonal_study(run_lean_kernel=False)
    assert r1["summary_sha256"] == r2["summary_sha256"] and r1["h1"]["valid_two_sided_brackets"] == 100 and r1["h1"]["dominance_over_l3_count"] == 100 and r1["h1"]["mean_l4_over_l3_gain"] >= 1.05
    assert r1["h1"]["p_fail_l4"] <= 0.36 and r1["h1"]["p_fail_l3"] >= 0.78 and (r1["h1"]["p_fail_l3"] - r1["h1"]["p_fail_l4"]) >= 0.42
    assert r1["h2_lean_targets"] == {"verified": 7, "total": 7, "classical_choice_count": 0, "custom_or_sorry_axioms": 0, "oracle_disagreements": 0}
    if has_lean:
        import os
        assert r1["h2_benchmarks"]["total_kernel_sec"] > 0.0
        if os.environ.get("DSDL_ASSERT_HOST_TIMING") == "1":
            assert r1["h2_benchmarks"]["total_kernel_sec"] <= 75.0
    assert max(r1["h3_canonical"]["K_7"]["gap_l4"], r1["h3_canonical"]["K7_EdgePaste_12"]["gap_l4"]) <= 0.02 and r1["h3_canonical"]["K_9"]["gap_l4"] >= 0.48
    assert r1["nc1_mattis"]["verified"] == 20 and r1["nc1_mattis"]["max_gap"] <= 0.05 and r1["nc1_mattis"]["max_active_cut_weight"] == 0.0 and r1["nc4_max_dp_vs_bruteforce_err"] == 0.0
