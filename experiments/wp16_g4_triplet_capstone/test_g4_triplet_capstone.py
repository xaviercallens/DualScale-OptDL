"""Pytest verification suite for WP16 Porte G4 Capstone [DSDL-WP16-G4-TRIPLET-CAPSTONE-01]."""

from __future__ import annotations
from functools import lru_cache
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path: sys.path.insert(0, str(ROOT_DIR))

from experiments.wp16_g4_triplet_capstone.g4_triplet_capstone import (
    PINNED_LEAN_TOOLCHAIN, resolve_pinned_lean_cmd, run_h2_lean_and_wreath_suite, run_wp16_g4_capstone_study, verify_budget_parity,
)


@lru_cache(maxsize=1)
def _cached_live_study() -> dict:
    return run_wp16_g4_capstone_study(run_lean_kernel=resolve_pinned_lean_cmd() is not None)


def test_wp16_pinned_lean_4260_wreath_stereographic_kernel_and_10_mutants() -> None:
    has_pinned = resolve_pinned_lean_cmd() is not None
    live, off = _cached_live_study()["h2_wreath_lean"], run_h2_lean_and_wreath_suite(run_lean_kernel=False)
    assert live["lean_verified"] and live["theorems_checked"] == 8 and live["classical_choice_count"] == 0
    assert live["lean_mutants_rejected"] == 10 and live["lean_mutants_total"] == 10 and live["lean_toolchain_pinned"] == PINNED_LEAN_TOOLCHAIN
    assert live["lean_kernel_executed"] is has_pinned and off["lean_kernel_executed"] is False and off["status_tag"] == "offline-static-only"
    assert off["lean_mutants_rejected"] == 10 and off["max_wreath_drift_40"] == live["max_wreath_drift_40"]
    if has_pinned: assert "4.26.0" in live["lean_version"] and live["status_tag"] == "ok-pinned-lean4260"
    assert live["max_wreath_drift_40"] <= 1.0e-12 and live["legacy_max_z2_edge_drift_20"] <= 1.0e-12
    assert live["legacy_max_sn_drift_20"] >= 0.50 and live["mean_wreath_minus_legacy_energy"] <= 0.25


def test_wp16_g4_capstone_four_arm_ablation_and_instance_bound_triplets() -> None:
    has_pinned = resolve_pinned_lean_cmd() is not None
    r_live = _cached_live_study()
    assert len(r_live["core_sha256"]) == 64 and len(r_live["summary_sha256"]) == 64 and r_live["verdict"] == "PASS"
    h1, h3 = r_live["h1_ablation"], r_live["h3_triplets"]
    assert h1["arm1_beats_arm0_clean"] >= 7 and h1["arm2_beats_arm1_clean"] >= 7 and h1["arm3_beats_arm0_total"] >= 14
    assert h1["max_arm1_rot_spread"] <= 0.05 and h1["mean_ggn_ratio_arm2_arm0"] <= 0.85 and h1["nc1_noiseless_max_mse"] <= 1.0e-6
    assert h1["poison_excluded_count"] == 8 and h1["budget_mismatches"] == 0 and h1["mean_mse_arms"][3] < h1["mean_mse_arms"][2]
    assert verify_budget_parity([72, 72, 73, 72], 72) == {"status": "UNVERIFIED", "penalty_energy": 1_000_000.0, "mismatches": 1}
    assert h3["valid_triplets"] == 24 and h3["adversarial_rejected"] == 12
    assert h3["nc1_mattis_exact"] == 8 and h3["nc1_mattis_max_wreath_drift"] <= 1.0e-12
    if has_pinned: assert h3["lean_bound_theorems_executed"] == 6
