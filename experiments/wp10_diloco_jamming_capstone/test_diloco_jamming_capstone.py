"""Pytest suite for pre-registered WP10 DiLoCo-LoRA E8-Occam Re-Basin & Periodic Yukawa Torus Study [DSDL-WP10-DILOCO-REBASIN-JAMMING-01]."""

from __future__ import annotations
from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from experiments.wp10_diloco_jamming_capstone.diloco_jamming_capstone import check_ll05_voronoi_deadzone, run_nc4_telemetry_audit, run_wp10_capstone_study

def test_wp10_ll05_voronoi_and_nc4_fail_closed() -> None:
    ll05, nc4 = check_ll05_voronoi_deadzone(), run_nc4_telemetry_audit()
    assert ll05["dynamic_e8_residual_ratio"] <= 0.08 and ll05["static_e8_deadzone_ratio"] >= 0.84
    assert nc4["rejected"] == 6 and nc4["total"] == 6

def test_wp10_full_preregistered_capstone_and_determinism() -> None:
    r1, r2 = run_wp10_capstone_study(), run_wp10_capstone_study()
    assert r1["summary_sha256"] == r2["summary_sha256"]
    h1, h2, h3 = r1["h1_diloco"], r1["h2_rebasin_ll14"], r1["h3_yukawa_torus"]
    assert h1["dynamic_e8_residual_ratio"] <= 0.08 and h1["static_e8_deadzone_ratio"] >= 0.84
    assert h1["straggler_ratcheted_count"] >= 70
    assert h1["mean_ggn_trace_ds"] < h1["mean_ggn_trace_std"]
    assert h1["p_fail_ds_unaligned"] <= 0.36 and h1["p_fail_std"] >= 0.72 and (h1["p_fail_std"] - h1["p_fail_ds_unaligned"]) >= 0.36
    assert h2["mean_unaligned_barrier_ratio"] >= 1.80 and h2["mean_rebasin_barrier_ratio"] <= 1.08
    assert h2["stratum4_fail_unaligned"] >= 0.88 and h2["stratum4_fail_rebasin"] <= 0.12
    assert h3["max_evals_any_arm"] <= 600 and h3["commensurate_floor_violations"] == 0
    assert h3["commensurate_trap_rate_thermal_ewald"] <= 0.10 and h3["incommensurate_trap_rate_thermal_ewald"] == 1.0
    assert h3["p_trap_thermal_ewald"] <= 0.36 and h3["p_trap_det_ewald"] >= 0.56 and h3["p_trap_quench"] >= 0.72
    assert (h3["p_trap_quench"] - h3["p_trap_thermal_ewald"]) >= 0.36 and (h3["p_trap_det_ewald"] - h3["p_trap_thermal_ewald"]) >= 0.20
    assert 0.835 <= r1["nc1_e8_vs_z8_mse_ratio"] <= 0.885
    assert r1["nc2_identity"]["max_frobenius_err"] <= 1e-12 and abs(r1["nc2_identity"]["homogeneous_barrier_ratio"] - 1.0) <= 1e-12
    assert r1["nc3_a2_crystal"]["abs_err_vs_rust"] <= 1e-10 and r1["nc3_a2_crystal"]["grad_norm_a2"] <= 1e-12 and r1["nc3_a2_crystal"]["defects_a2"] == 0
