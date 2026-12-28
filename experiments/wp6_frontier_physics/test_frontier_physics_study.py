"""Pytest verification suite for pre-registered WP6 frontier physics study (`DSDL-PHYS-FRONTIER-01`)."""

from __future__ import annotations

from pathlib import Path
import sys
import numpy as np
import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from experiments.wp6_frontier_physics.frontier_physics_study import (  # noqa: E402
    check_toulouse_parity,
    run_full_frontier_campaign,
    run_h1_and_nc1,
    run_h2_and_nc2,
    run_h3_h4_nc3_nc4,
    solve_crooks_bar,
    verify_delorme_poljak_bound,
)


def test_h1_and_nc1_jamming_bezier_mode_connectivity_rg_escape_and_noise_null() -> None:
    res = run_h1_and_nc1()
    assert res["jammed_m2_loss_min"] >= 0.12
    assert res["overparam_m24_loss_max"] <= 0.015
    assert res["mean_b_lin"] >= 0.04 and res["mean_b_bezier"] <= 0.02 and res["mode_conn_ratio"] <= 0.25
    assert res["p_fail_dualscale"] <= 0.28 and res["p_fail_monoscale"] >= 0.55
    assert (res["p_fail_monoscale"] - res["p_fail_dualscale"]) >= 0.27
    assert res["nc1_max_train_mse"] <= 0.03 and (0.44 <= res["nc1_mean_test_acc"] <= 0.56)


def test_h2_nc2_crooks_bar_and_honest_h2b_fast_quench_retraction() -> None:
    res = run_h2_and_nc2()
    df_exact = res["df_exact"]
    assert (res["mean_w_fwd"] - df_exact) >= 0.25 and (res["mean_w_fwd"] + res["mean_w_rev"]) >= 0.48
    assert 0.90 <= res["crooks_slope_beta"] <= 1.10 and abs(res["df_bar"] - df_exact) <= 0.025
    assert res["nc2_mean_w_fwd"] >= 0.25 and abs(res["nc2_df_bar"]) <= 0.025
    # Pre-registered fast quench dt=0.05 (De = 2.08 > 1) triggered kill criterion (ratio 1.0193 > 0.75):
    assert res["h2b_prereg_verdict"] == "RETRACTED_KILL_CRITERION_TRIGGERED"
    assert res["exploratory_not_preregistered"]["slow_dt050_w_diss_ratio"] <= 0.75


def test_h3_h4_and_nc3_dirac_confinement_mattis_null_and_sk24_overlap_gap_boundary() -> None:
    res = run_h3_h4_nc3_nc4()
    assert (res["egs_r1"], res["egs_r2"], res["egs_r3"]) == (-70.0, -68.0, -66.0)
    assert res["r2_max_z2_drift"] <= 1.0e-12 and (res["r2_mean_standard"] - res["r2_mean_hodge"]) >= 2.0
    assert res["h3b_prereg_verdict"] == "PARTIAL_2_OF_4_SUBMETRICS"
    assert res["nc3_frustrated_max"] == 0 and abs(res["nc3_mean_hodge"] + 72.0) <= 1.0e-12
    assert res["nc3_std_hodge"] <= 1.0e-12 and res["nc3_mean_standard"] >= -69.0
    assert res["sk24_max_z2_drift"] <= 1.0e-12 and res["sk24_mean_pt"] < res["sk24_mean_hodge"]


def test_nc4_three_fail_closed_physics_invariant_guards() -> None:
    with pytest.raises(ValueError, match="Clausius"):
        solve_crooks_bar(np.full(64, -2.0), np.full(64, -2.0), beta=1.0)
    lap_c4 = np.array([[2, -1, 0, -1], [-1, 2, -1, 0], [0, -1, 2, -1], [-1, 0, -1, 2]], dtype=np.float64)
    assert abs(verify_delorme_poljak_bound(lap_c4, np.zeros(4)) - 4.0) <= 1.0e-12
    with pytest.raises(ValueError, match="zero-sum"):
        verify_delorme_poljak_bound(lap_c4, np.ones(4))
    flux_bad = np.ones(36, dtype=np.float64)
    flux_bad[7] = -1.0
    with pytest.raises(ValueError, match="Toulouse"):
        check_toulouse_parity(flux_bad)


def test_deterministic_canonical_receipt_sha256_replay() -> None:
    r1, r2 = run_full_frontier_campaign(), run_full_frontier_campaign()
    assert r1["receipt_sha256"] == r2["receipt_sha256"] == "6a29d26e42ece60778273e7143bbfd941f3dce814f14ab39eb7fbb2276d53a21"
