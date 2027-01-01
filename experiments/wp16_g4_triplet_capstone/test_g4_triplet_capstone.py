"""Pytest verification suite for WP16 Porte G4 Capstone [DSDL-WP16-G4-TRIPLET-CAPSTONE-01]."""

from __future__ import annotations
import copy
from functools import lru_cache
import sys
from pathlib import Path
from unittest.mock import patch

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path: sys.path.insert(0, str(ROOT_DIR))

from experiments.wp16_g4_triplet_capstone import g4_triplet_capstone as g4
from experiments.wp16_g4_triplet_capstone.g4_triplet_capstone import (
    PINNED_LEAN_TOOLCHAIN, _build_g4_benchmark, _seal, build_g4_triplet,
    resolve_pinned_lean_cmd, run_h2_lean_and_wreath_suite, run_wp16_g4_capstone_study,
    verify_budget_parity, verify_g4_triplet,
)


@lru_cache(maxsize=1)
def _cached_live_study() -> dict:
    return run_wp16_g4_capstone_study(run_lean_kernel=resolve_pinned_lean_cmd() is not None)


def test_wp16_pinned_lean_4260_wreath_stereographic_kernel_and_10_mutants() -> None:
    has_pinned = resolve_pinned_lean_cmd() is not None
    live, off = _cached_live_study()["h2_wreath_lean"], run_h2_lean_and_wreath_suite(run_lean_kernel=False)
    assert live["lean_verified"] and live["classical_choice_count"] == 0 and live["lean_toolchain_pinned"] == PINNED_LEAN_TOOLCHAIN
    assert live["lean_kernel_executed"] is has_pinned and off["lean_kernel_executed"] is False and off["status_tag"] == "offline-static-only"
    assert off["theorems_checked"] == 0 and off["lean_mutants_rejected"] == 2 and off["max_wreath_drift_40"] == live["max_wreath_drift_40"]
    if has_pinned:
        assert "4.26.0" in live["lean_version"] and live["status_tag"] == "ok-pinned-lean4260"
        assert live["theorems_checked"] == 8 and live["lean_mutants_rejected"] == 10 and live["lean_mutants_total"] == 10
    with patch.object(g4, "resolve_pinned_lean_cmd", return_value=None):
        fc = run_h2_lean_and_wreath_suite(run_lean_kernel=True)
        assert fc["lean_verified"] is False and fc["status_tag"] == "no-lean-binary" and fc["theorems_checked"] == 0
    assert live["max_wreath_drift_40"] <= 1.0e-12 and live["legacy_max_z2_edge_drift_20"] <= 1.0e-12
    assert live["legacy_max_sn_drift_20"] >= 0.50 and live["mean_wreath_minus_legacy_energy"] <= 0.25


def test_wp16_g4_capstone_four_arm_ablation_and_instance_bound_triplets() -> None:
    has_pinned = resolve_pinned_lean_cmd() is not None
    r_live = _cached_live_study()
    assert len(r_live["core_sha256"]) == 64 and len(r_live["summary_sha256"]) == 64
    assert r_live["verdict"] == ("PASS" if has_pinned else "STATIC_ONLY_NO_LEAN_KERNEL")
    h1, h3 = r_live["h1_ablation"], r_live["h3_triplets"]
    assert h1["arm1_beats_arm0_clean"] >= 7 and h1["arm2_beats_arm1_clean"] >= 7 and h1["arm3_beats_arm0_total"] >= 14
    assert h1["max_arm1_rot_spread"] <= 0.05 and h1["mean_ggn_ratio_arm2_arm0"] <= 0.85 and h1["nc1_noiseless_max_mse"] <= 1.0e-6
    assert h1["poison_excluded_count"] == 8 and h1["budget_mismatches"] == 0 and h1["mean_mse_arms"][3] < h1["mean_mse_arms"][2]
    assert verify_budget_parity([72, 72, 73, 72], 72) == {"status": "UNVERIFIED", "penalty_energy": 1_000_000.0, "mismatches": 1}
    assert h3["valid_triplets"] == 24 and h3["adversarial_rejected"] == 12
    assert h3["nc1_mattis_exact"] == 8 and h3["nc1_mattis_max_wreath_drift"] <= 1.0e-12
    if has_pinned: assert h3["lean_bound_theorems_executed"] == 6
    c0 = _build_g4_benchmark(0); p0 = build_g4_triplet(c0, "g4_reg_0", 20261299)
    assert verify_g4_triplet(p0, c0, False)["status"] == "VERIFIED"
    m_backdoor = _seal({**copy.deepcopy(p0), "force_lean_verdict": True})
    m_bool = copy.deepcopy(p0); m_bool["n_vertices"] = True; m_bool = _seal(m_bool)
    m_bool_x = copy.deepcopy(p0); m_bool_x["x_cand"] = [True] * c0.n_vertices; m_bool_x = _seal(m_bool_x)
    m_nan_d = copy.deepcopy(p0); m_nan_d["sos_cert"]["e_dual_float"] = float("nan"); m_nan_d = _seal(m_nan_d)
    m_forged_hi = copy.deepcopy(p0); m_forged_hi["flow_dyadic_weights"] = [0.0] * len(p0["flow_dyadic_weights"])
    m_forged_hi["f_var_interval"] = [p0["e_cand"], p0["e_cand"]]; m_forged_hi["f_var_upper"] = p0["e_cand"]; m_forged_hi = _seal(m_forged_hi)
    m_sos_def = copy.deepcopy(p0); m_sos_def["lean_source"] = p0["lean_source"].replace("def sos_g4_reg_0", "def sos_other", 1); m_sos_def = _seal(m_sos_def)
    m_ising0 = copy.deepcopy(p0); m_ising0["lean_source"] = p0["lean_source"].replace("(-j) * (spin s u * spin s v) + evalIsing s rest", "0", 1); m_ising0 = _seal(m_ising0)
    for bad in (None, m_backdoor, m_bool, m_bool_x, m_nan_d, m_forged_hi, m_sos_def, m_ising0):
        assert verify_g4_triplet(bad, c0, False)["status"] == "UNVERIFIED"  # type: ignore[arg-type]
    if has_pinned:
        assert verify_g4_triplet(m_ising0, c0, True)["status"] == "UNVERIFIED"
