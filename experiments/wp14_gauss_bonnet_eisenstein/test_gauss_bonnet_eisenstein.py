"""Pytest verification suite for WP14 Constructive Lean 4.26.0 Gauss-Bonnet & Eisenstein Kernel + HNF Yukawa LL-18 Resolution [DSDL-WP14-GAUSS-BONNET-EISENSTEIN-01]."""

from __future__ import annotations
import functools, sys
from pathlib import Path
import numpy as np

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from experiments.wp14_gauss_bonnet_eisenstein.gauss_bonnet_eisenstein import (
    A2_ATOM_AREA, BASE_SEED, PINNED_LEAN_TOOLCHAIN, exact_hnf_minkowski_sublattice, exact_hnf_seed,
    periodic_torus_delaunay_topology, resolve_pinned_lean_cmd,
    run_wp14_gauss_bonnet_eisenstein_study, run_wp14_lean_and_mutant_suite,
)


@functools.lru_cache(maxsize=1)
def _cached_study() -> dict:
    return run_wp14_gauss_bonnet_eisenstein_study(run_lean_kernel=(resolve_pinned_lean_cmd() is not None))


def test_wp14_pinned_lean_4260_kernel_and_14_mutants() -> None:
    has_pinned = resolve_pinned_lean_cmd() is not None
    res = run_wp14_lean_and_mutant_suite(run_lean_kernel=has_pinned)
    off = run_wp14_lean_and_mutant_suite(run_lean_kernel=False)
    assert off["lean_kernel_executed"] is False and off["base_verified"] is False and off["theorems_checked"] == 0 and off["mutants_rejected"] == 6
    assert res["lean_toolchain_pinned"] == PINNED_LEAN_TOOLCHAIN and res["lean_kernel_executed"] is has_pinned
    if has_pinned:
        assert res["base_verified"] and res["theorems_checked"] == 14 and res["classical_choice_count"] == 0
        assert res["mutants_rejected"] == 14 and res["mutants_total"] == 14 and "4.26.0" in res["lean_version"]


def test_wp14_full_preregistered_study_and_live_cell_determinism() -> None:
    r1 = _cached_study()
    r_off = run_wp14_gauss_bonnet_eisenstein_study(run_lean_kernel=False)
    has_pinned = resolve_pinned_lean_cmd() is not None
    h1, h2, h3 = r1["h1_lean"], r1["h2_yukawa_hierarchy"], r1["h3_gauss_bonnet"]
    assert h1["lean_kernel_executed"] is has_pinned
    if has_pinned:
        assert h1["theorems_checked"] == 14 and h1["classical_choice_count"] == 0 and h1["mutants_rejected"] == 14
        assert r1["core_sha256"] != r_off["core_sha256"]
    assert h2["c6_nonloesch_zero_strain_count"] == 0 and h2["c6_nonloesch_min_excess"] >= 0.0015
    assert h2["min_hnf_6regular_rate"] >= 0.90 and h2["max_hnf_emin_gap_ge31"] <= 1.0e-9 and h2["n29_selfwrap_exact_diff"] <= 1.0e-9
    assert h3["torus_zero_charge_count"] == 240 and h3["torus_euler_zero_count"] == 240 and h3["sphere_charge_twelve_count"] == 3
    assert r1["nc1_integer_oracle"] == {"mod3_eq_2_violations": 0, "hnf_bounded_7_to_60": 54}
    assert r1["nc4_gate"]["max_area_drift"] <= 1.0e-11 and r1["nc4_gate"]["budget_overruns"] == 0 and r1["nc4_gate"]["tampered_rejected"] == 4
    for n_live in (35, 41):
        s_a, b_a = exact_hnf_seed(n_live, float(n_live) * A2_ATOM_AREA, np.random.default_rng(BASE_SEED + n_live))
        s_b, b_b = exact_hnf_seed(n_live, float(n_live) * A2_ATOM_AREA, np.random.default_rng(BASE_SEED + n_live))
        assert np.array_equal(s_a, s_b) and np.array_equal(b_a, b_b)
        deg, _, faces, chi = periodic_torus_delaunay_topology(s_a, b_a)
        assert faces == 2 * n_live and chi == 0 and int(np.sum(6 - deg)) == 0
    assert exact_hnf_minkowski_sublattice(35)[3] == exact_hnf_minkowski_sublattice(41)[3]
    assert len(r1["core_sha256"]) == 64 and len(r1["summary_sha256"]) == 64
