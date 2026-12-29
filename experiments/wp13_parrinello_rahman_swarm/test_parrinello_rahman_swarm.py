"""Pytest verification suite for pre-registered WP13 (`DSDL-WP13-PARRINELLO-RAHMAN-SWARM-01`)."""

from __future__ import annotations
import functools, math, sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from experiments.wp13_parrinello_rahman_swarm.parrinello_rahman_swarm import BASE_SEED, CELL_BUDGET, _run_k8_trial, _run_variable_cell_protocol, _sample_sheared_box, run_wp13_study


@functools.lru_cache(maxsize=1)
def _cached_study() -> dict:
    return run_wp13_study()


def test_wp13_parrinello_rahman_honest_ll18_refutation_and_k8_rebasin() -> None:
    res = _cached_study()
    h1, h2, h3 = res["h1_sheared_n36"], res["h2_loeschian_ll18"], res["h3_k8_rebasin"]
    assert h1["max_evals_used"] <= CELL_BUDGET and h1["max_area_drift"] <= 1.0e-10
    assert h1["fixed_cell_trap_rate"] >= 0.85 and h1["parrinello_rahman_trap_rate"] <= 0.15
    assert 4.0 - 1.0e-9 <= h1["min_final_reduced_u_ds"] <= h1["max_final_reduced_u_ds"] <= 4.75
    assert h2["n37_defect_free_rate"] >= 0.80
    assert h2["prereg_verdict"] == "PARTIAL_REFUTED_COHERENT_ELASTIC_STRAIN"
    assert h2["n35_coherent_strained_zero_defect_rate"] > 0.0
    assert h2["mean_e_per_particle_n35"] > h2["mean_e_per_particle_n37"] >= h2["bulk_a2_e_per_particle"] - 1.0e-4
    assert h3["mean_unaligned_barrier_ratio"] >= 4.0
    assert h3["attacked_anchor0_fail_rate"] >= 0.75 and h3["overall_consensus_fail_rate"] <= 0.10
    assert h3["attacked_w0_ratcheted_count"] >= 18
    assert h3["max_consensus_perm_drift"] <= 1.0e-11 and h3["mean_anchor0_perm_shift"] >= 0.25


def test_wp13_negative_controls_and_deterministic_sha256_replay() -> None:
    r1 = _cached_study()
    nc1 = r1["nc1_ubowl_sl2z"]
    assert nc1["min_u_ds_over_200"] >= 4.0 - 1.0e-12 and abs(nc1["u_ds_identity"] - 4.0) <= 1.0e-12
    assert abs(nc1["u_ds_hex_rhombus"] - (8.0 / math.sqrt(3.0))) <= 1.0e-11
    assert nc1["max_sl2z_energy_diff"] <= 1.0e-11 and nc1["max_sl2z_det_diff"] <= 1.0e-12
    assert r1["nc2_unreduced_mean_u_ds"] >= 5.5 and abs(r1["nc3_homogeneous_barrier_ratio"] - 1.0) <= 1.0e-9
    assert r1["nc4_mutants"] == {"rejected": 6, "total": 6}
    s0, b0 = _sample_sheared_box(36, BASE_SEED)
    assert _run_variable_cell_protocol(s0, b0, BASE_SEED + 300, True)[2] == _run_variable_cell_protocol(s0, b0, BASE_SEED + 300, True)[2]
    assert _run_k8_trial(20) == _run_k8_trial(20) and len(r1["summary_sha256"]) == 64
