"""Pytest verification suite for pre-registered WP13 (`DSDL-WP13-PARRINELLO-RAHMAN-SWARM-01`)."""

from __future__ import annotations
import functools, math, sys
from pathlib import Path
import numpy as np

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from experiments.wp13_parrinello_rahman_swarm.parrinello_rahman_swarm import (
    A2_ATOM_AREA,
    BASE_SEED,
    CELL_BUDGET,
    TARGET_KAPPA,
    _SHIFTS2,
    _loeschian_seed_cell,
    _run_k8_trial,
    _run_variable_cell_protocol,
    _sample_sheared_box,
    count_cell_defects,
    run_wp13_study,
    verify_wp13_receipt,
    yukawa_cell_energy_grad,
)

EXPECTED_SUMMARY_SHA256 = "ebeed9b4488f3ca37e73fdf5644c1676bc21c3c9559649314f891a47294be1b6"


@functools.lru_cache(maxsize=1)
def _cached_study() -> dict:
    return run_wp13_study()


def _exact_a2_supercell(p: int, q: int) -> tuple[np.ndarray, np.ndarray]:
    e1, e2 = np.array([1.0, 0.0]), np.array([0.5, 0.5 * math.sqrt(3.0)])
    b_mat = np.vstack([p * e1, q * e2])
    frac = np.array([[i / p, j / q] for i in range(p) for j in range(q)], dtype=np.float64)
    return frac, b_mat


def test_wp13_parrinello_rahman_t0_h2_retraction_and_k8_rebasin() -> None:
    res = _cached_study()
    assert res["summary_sha256"] == EXPECTED_SUMMARY_SHA256
    h1, h2, h3 = res["h1_sheared_n36"], res["h2_loeschian_ll18"], res["h3_k8_rebasin"]
    assert h1["max_evals_used"] <= CELL_BUDGET and h1["max_area_drift"] <= 1.0e-10
    assert h1["fixed_cell_trap_rate"] >= 0.85 and 0.0 < h1["fixed_cell_defect_rate"] < 1.0
    assert h1["parrinello_rahman_trap_rate"] <= 0.15 and h1["identical_starts_trap_rate"] <= 0.15
    assert 4.0 - 1.0e-9 <= h1["min_final_reduced_u_ds"] <= h1["max_final_reduced_u_ds"] <= 4.75
    assert h2["prereg_verdict"] == "RETRACTED_BY_T0_KILL_CRITERION_TRIGGERED"
    assert h2["kill_criterion_triggered"] is True
    assert h2["n37_defect_free_rate_two_starts"] >= 0.80 and 0.0 < h2["n37_defect_free_rate_identical_starts"] < 0.80
    assert h2["n35_unstrained_non_equilateral_a2_zero_defect_rate"] > 0.0
    assert abs(h2["mean_e_per_particle_n37"] - h2["bulk_a2_e_per_particle"]) <= 2.0e-4
    assert h2["mean_e_per_particle_n35"] >= h2["bulk_a2_e_per_particle"] - 1.0e-5
    assert h3["mean_unaligned_barrier_ratio"] >= 4.0
    assert h3["attacked_anchor0_fail_rate"] >= 0.75 and h3["overall_consensus_fail_rate"] <= 0.10
    assert h3["overall_consensus_fail_rate"] <= h3["attacked_anchor0_shapley_fail_rate"] < h3["attacked_medoid_uniform_fail_rate"] < h3["attacked_anchor0_fail_rate"]
    assert h3["attacked_w0_ratcheted_count"] >= 18
    assert h3["max_consensus_perm_drift"] <= 1.0e-12 and h3["mean_anchor0_perm_shift"] >= 0.25


def test_wp13_defect_counter_self_images_negative_controls_and_sha256_replay() -> None:
    f36, b36 = _exact_a2_supercell(6, 6)
    f35, b35 = _exact_a2_supercell(5, 7)
    f49, b49 = _exact_a2_supercell(4, 9)
    assert count_cell_defects(f36, b36) == 0 and count_cell_defects(f35, b35) == 0
    assert count_cell_defects(f36[1:], b36) == 6
    f_disp = f36.copy()
    f_disp[0] = np.mod(f_disp[0] + np.array([0.08, 0.07]), 1.0)
    assert count_cell_defects(f_disp, b36) >= 2
    e36, _, _ = yukawa_cell_energy_grad(f36, b36, TARGET_KAPPA, shifts=_SHIFTS2, include_self_images=True)
    e35, _, _ = yukawa_cell_energy_grad(f35, b35, TARGET_KAPPA, shifts=_SHIFTS2, include_self_images=True)
    e49, _, _ = yukawa_cell_energy_grad(f49, b49, TARGET_KAPPA, shifts=_SHIFTS2, include_self_images=True)
    assert abs(e35 / 35.0 - e36 / 36.0) <= 1.0e-12 and abs(e49 / 36.0 - e36 / 36.0) <= 1.0e-12
    s_a, _ = _loeschian_seed_cell(37, 37 * A2_ATOM_AREA, np.random.default_rng(11))
    s_b, _ = _loeschian_seed_cell(37, 37 * A2_ATOM_AREA, np.random.default_rng(22))
    assert not np.allclose(s_a, s_b)
    r1 = _cached_study()
    nc1 = r1["nc1_ubowl_sl2z"]
    assert nc1["min_u_ds_over_200"] >= 4.0 - 1.0e-12 and abs(nc1["u_ds_identity"] - 4.0) <= 1.0e-12
    assert abs(nc1["u_ds_hex_rhombus"] - (8.0 / math.sqrt(3.0))) <= 1.0e-9
    assert nc1["max_sl2z_energy_diff"] <= 1.0e-11 and nc1["max_sl2z_det_diff"] <= 1.0e-12
    assert r1["nc2_verdict"] == "REFUTED_DESCENT_REDUCES_SHEAR"
    assert r1["nc2_unreduced_mean_u_ds"] < r1["nc2_unreduced_initial_mean_u_ds"]
    assert abs(r1["nc3_homogeneous_norm_ratio"] - 1.0) <= 1.0e-9
    assert r1["nc4_mutants"] == {"live_receipt_verified": True, "rejected": 6, "total": 6}
    assert verify_wp13_receipt({"b_mat": b36, "target_area": 36 * A2_ATOM_AREA, "u_ds": 8.0 / math.sqrt(3.0), "evals_used": 100, "gauge_q": np.eye(8), "joules": [1.0]})
    assert not verify_wp13_receipt({"b_mat": b36, "target_area": 35 * A2_ATOM_AREA, "u_ds": 8.0 / math.sqrt(3.0), "evals_used": 100, "gauge_q": np.eye(8), "joules": [1.0]})
    s0, b0 = _sample_sheared_box(36, BASE_SEED)
    assert _run_variable_cell_protocol(s0, b0, BASE_SEED + 300, True)[2] == _run_variable_cell_protocol(s0, b0, BASE_SEED + 300, True)[2]
    assert _run_k8_trial(20)["mse_consensus"] == _run_k8_trial(20)["mse_consensus"]
