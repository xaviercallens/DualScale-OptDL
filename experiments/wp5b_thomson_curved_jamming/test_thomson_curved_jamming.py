"""Pytest verification suite for offline coach-clean WP5b Thomson curved-manifold & Delta-LoRA suite."""

from __future__ import annotations
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from experiments.wp5b_thomson_curved_jamming.thomson_curved_jamming import run_wp5b_thomson_curved_study


def test_wp5b_thomson_saddle_escape_and_gauss_bonnet_twelve_pentagons() -> None:
    res = run_wp5b_thomson_curved_study()
    by_n = {r["n"]: r for r in res["thomson_saddles"]}
    for n_p in (12, 24, 32):
        row = by_n[n_p]
        assert row["saddle_grad_norm"] <= 1.0e-12 and row["saddle_min_eig"] < -1.0
        assert row["first_order_gap"] >= 0.15 and row["dualscale_abs_gap"] <= 1.0e-8
        assert row["evals_used"] <= 900
        # Euler-Gauss-Bonnet topological law on S^2 (chi = 2): sum_i (6 - z_i) == 12
        assert row["gauss_bonnet_charge"] == 12
    assert by_n[12]["pentagons"] == 12 and by_n[12]["hexagons"] == 0
    assert by_n[32]["pentagons"] == 12 and by_n[32]["hexagons"] == 20


def test_wp5b_delta_lora_fix_ll19_and_deterministic_sha256() -> None:
    r1, r2 = run_wp5b_thomson_curved_study(), run_wp5b_thomson_curved_study()
    ll19 = r1["ll19_delta_lora"]
    # Cumulative multi-round filtering over-damps mid/high singular modes; Delta-LoRA filtering fixes it
    assert ll19["cumulative_rel_err"] >= 0.25
    assert ll19["delta_rel_err"] <= 0.06 and ll19["delta_rel_err"] < ll19["unfiltered_rel_err"]
    assert len(r1["summary_sha256"]) == 64 and r1["summary_sha256"] == r2["summary_sha256"]
