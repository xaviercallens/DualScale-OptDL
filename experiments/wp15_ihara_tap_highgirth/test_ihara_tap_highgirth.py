"""Pytest verification suite for WP15 Z2-Equivariant Ihara-Bass & TAP Onsager High-Girth PI-GNN [DSDL-WP15-IHARA-TAP-HIGHGIRTH-01]."""

from __future__ import annotations
import functools, sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from experiments.wp15_ihara_tap_highgirth.ihara_tap_highgirth import (
    SparseIharaTAPPIGNN, build_cubic_girth8_instance, global_bfs_girth,
    run_wp15_ihara_tap_study, verify_tree_nonbacktracking_cancellation,
)


@functools.lru_cache(maxsize=1)
def _cached_study() -> dict:
    return run_wp15_ihara_tap_study()


def test_wp15_tree_ihara_nonbacktracking_echo_cancellation() -> None:
    tr = verify_tree_nonbacktracking_cancellation()
    assert tr["max_ihara_source_echo"] <= 1.0e-14 and tr["min_backtracking_echo"] >= 2.0 and tr["max_tree_z2_err"] <= 1.0e-14


def test_wp15_full_preregistered_study_and_live_cell_determinism() -> None:
    r1 = _cached_study()
    assert r1["gpu_vram_used_mib"] == 0 and len(r1["summary_sha256"]) == 64
    h1, h2 = r1["h1"], r1["h2_ablation"]
    assert h1["max_z2_gauge_drift_n512"] <= 1.0e-12 and h1["mean_std_z2_drift_n512"] >= 8.0
    assert h1["strata_improving_over_wp12"] == 5 and h1["paired_win_rate_over_wp12"] >= 0.78 and h1["paired_win_rate_over_std"] >= 0.95
    s4, s5 = h2["s4_reg8_girth6"], h2["s5_cubic_girth8"]
    assert s5["min_global_bfs_girth"] >= 8 and s5["ihara_only_gain"] >= 3.0 and s5["tap_only_gain"] >= 3.0
    assert s5["combined_gain"] >= 6.5 and s5["gain_over_sa"] >= 2.5
    assert s4["combined_gain"] >= 14.0 and s4["ll17_gap_reduction_frac"] >= 0.50 and s4["synergy"] > 0.0
    nc1, nc3 = r1["nc1_mattis_girth8"], r1["nc3_budget_gate"]
    assert nc1["min_global_bfs_girth"] >= 8 and nc1["mean_ihara_frustration"] <= 0.12 and s5["mean_frustrated_ihara_f"] >= 0.30
    assert nc1["min_gs_recovery_ratio"] >= 0.96 and nc1["max_z2_drift"] <= 1.0e-12
    assert nc3 == {"clean_budget_mismatches": 0, "mutants_rejected": 6, "mutants_total": 6}
    # Recompute 2 live girth-8 cells independently from scratch to verify determinism
    solver = SparseIharaTAPPIGNN(8)
    for idx_live in (0, 7):
        c_a, c_b = build_cubic_girth8_instance(idx_live), build_cubic_girth8_instance(idx_live)
        assert global_bfs_girth(c_a.n_vertices, c_a.edges) >= 8
        assert solver.solve(c_a, 110).discrete_energy == solver.solve(c_b, 110).discrete_energy
