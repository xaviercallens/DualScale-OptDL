#![forbid(unsafe_code)]
//! Cargo cross-module and cross-work-package integration suite for WP3 (`rust/tests/integration_wp3_pipeline.rs`).

use dualscale_optdl_wp3::compensated::{run_cancellation_benchmark, NeumaierSum};
use dualscale_optdl_wp3::ewald_homotopy::{
    build_a2_torus_system, build_ideal_a2_lattice, relax_fixed_kappa_budgeted,
    run_yukawa_jamming_benchmark, TARGET_KAPPA,
};
use dualscale_optdl_wp3::hessian_probe::{
    probe_yukawa_hessian_lanczos, run_square_saddle_control, PeriodicYukawa2D,
};
use dualscale_optdl_wp3::interval::{
    critical_cycle_symplectic_max_iv, enclose_xy4_pitchfork_bifurcation,
    quartic_symplectic_bound_iv, Iv,
};
use dualscale_optdl_wp3::SplitMix64;
use std::fs;
use std::path::Path;

#[test]
fn test_wp1_dual_scale_ubowl_floor_certified_in_outward_intervals() {
    // Cross-checks WP1 `DualScaleTrace.dualScaleVec_ge`: sum_{i=1}^d (g_i + 1/g_i) >= 2*d for g_i > 0
    let mut rng = SplitMix64::new(20261228);
    let d = 8usize;
    let floor = Iv::from_i64((2 * d) as i64);

    for _trial in 0..64 {
        let mut acc = Iv::point(0.0);
        for _ in 0..d {
            let g_val = 2.0_f64.powf(rng.uniform(-4.0, 4.0));
            let g = Iv::point(g_val);
            acc = acc + g + (Iv::from_i64(1) / g);
        }
        // Every non-identity spectrum strictly exceeds 2*d
        assert!(
            acc.lo >= floor.lo - 1.0e-12 && acc.hi > floor.hi,
            "U-bowl interval [{}, {}] violated 2d={}",
            acc.lo,
            acc.hi,
            2 * d
        );
    }

    // Identity g_i == 1 encloses exact equality 2*d
    let mut acc_id = Iv::point(0.0);
    for _ in 0..d {
        let g = Iv::from_i64(1);
        acc_id = acc_id + g + (Iv::from_i64(1) / g);
    }
    assert!(acc_id.contains((2 * d) as f64));
}

#[test]
fn test_wp1_born_rational_witness_3_fifths_certified_in_wp3_iv() {
    // Cross-checks WP1 `born_symplectic_floor_non_vacuous` at delta = 3/5:
    // 8/3 - (3/5)^4 / 6 == 8/3 - 81 / 3750 == 8/3 - 27 / 1250 -> wait: (3/5)^4 / 6 = 81 / (625 * 6) = 27 / 1250,
    // and 8/3 - 27/1250 = (10000 - 81) / 3750 = 9919 / 3750 < 8/3!
    let delta = Iv::ratio(3, 5);
    let s_max = critical_cycle_symplectic_max_iv(delta);
    let q_bound = quartic_symplectic_bound_iv(delta);
    let exact_rat = Iv::ratio(9919, 3750);
    let eight_thirds = Iv::ratio(8, 3);

    assert!(q_bound.overlaps(exact_rat));
    assert!(s_max.strictly_less_than(q_bound));
    assert!(q_bound.strictly_less_than(eight_thirds));
}

#[test]
fn test_end_to_end_saddle_detection_escape_and_positive_post_escape_curvature() {
    // End-to-end integration on a 6x6 periodic square lattice (N=36, Lx=6, Ly=6, Rc=4.8):
    // 1. Gradient-only relaxation stalls immediately at step 1 on the zero-gradient square saddle.
    // 2. Lanczos probe detects lambda_min_proj < -0.10.
    // 3. Stepping along unstable_direction + budgeted BB relaxation drops energy by > 0.10 and reaches lambda_min_proj > 0.01.
    let n = 36usize;
    let sys = PeriodicYukawa2D::new(n, 6.0, 6.0, 4.8);
    let mut pos = Vec::with_capacity(2 * n);
    for iy in 0..6usize {
        for ix in 0..6usize {
            pos.push(ix as f64);
            pos.push(iy as f64);
        }
    }

    let mut stalled = pos.clone();
    let (e_saddle, g_saddle, used_stalled) =
        relax_fixed_kappa_budgeted(&sys, &mut stalled, TARGET_KAPPA, 200, 0.0, &mut None);
    assert_eq!(used_stalled, 1, "gradient-only solver must stall at step 1 on exact saddle");
    assert!(g_saddle < 1.0e-13);

    let probe_before = probe_yukawa_hessian_lanczos(&sys, &stalled, TARGET_KAPPA, 18, 20261228);
    assert!(
        probe_before.lambda_min_proj < -0.10,
        "expected negative curvature on 6x6 square saddle, got {}",
        probe_before.lambda_min_proj
    );

    for d in 0..(2 * n) {
        stalled[d] += 0.25 * probe_before.unstable_direction[d];
    }
    let (e_after, _g_after, used_escape) =
        relax_fixed_kappa_budgeted(&sys, &mut stalled, TARGET_KAPPA, 300, 0.0, &mut None);
    assert!(used_escape > 5 && used_escape <= 300);
    assert!(
        e_after < e_saddle - 1.0e-2,
        "expected BB energy drop > 1e-2 (100x prereg 1e-4), got {}",
        e_saddle - e_after
    );

    let full_ctrl = run_square_saddle_control(20261228);
    assert!(full_ctrl.energy_drop > 0.15);
    assert!(
        full_ctrl.post_escape_lambda_min_proj > 0.01,
        "post-escape basin must be strictly locally stable, got {}",
        full_ctrl.post_escape_lambda_min_proj
    );
}

#[test]
fn test_end_to_end_homotopy_reduces_coordination_defects_within_strict_budget() {
    let suite = run_yukawa_jamming_benchmark(20261228, 6, 600);
    assert_eq!(suite.a2_floor_violations, 0);
    for s in &suite.arm_summaries {
        assert!(s.max_budget_units_used <= 600);
    }
    // Arm-D (index 3) strictly lowers mean local coordination defects compared to Arm-A (index 0)
    assert!(
        suite.arm_summaries[3].mean_defect_particles < suite.arm_summaries[0].mean_defect_particles
    );
}

#[test]
fn test_saved_wp3_receipt_json_consistency_with_live_kernels() {
    let receipt_path = Path::new(env!("CARGO_MANIFEST_DIR"))
        .join("results")
        .join("wp3_receipt.json");
    let raw = fs::read_to_string(&receipt_path).expect("missing rust/results/wp3_receipt.json");

    assert!(raw.contains("\"prereg_id\": \"DSDL-WP3-01\""));
    assert!(raw.contains("\"forbid_unsafe_code\": true"));
    assert!(raw.contains("\"kill_criterion_triggered\": false"));

    // Cross-check live kernels against formatted values in saved receipt
    let h1 = run_cancellation_benchmark();
    let expected_dd_hi = format!("\"ddreal_hi\": {:.17e}", h1.ddreal_hi);
    assert!(raw.contains(&expected_dd_hi), "receipt mismatch on {expected_dd_hi}");

    let wc = enclose_xy4_pitchfork_bifurcation();
    let expected_wc_lo = format!("\"wc_lo\": {:.17e}", wc.lo);
    assert!(raw.contains(&expected_wc_lo), "receipt mismatch on {expected_wc_lo}");

    let saddle = run_square_saddle_control(20261228);
    let expected_lmin = format!("\"lambda_min_proj\": {:.12}", saddle.lambda_min_proj);
    assert!(raw.contains(&expected_lmin), "receipt mismatch on {expected_lmin}");

    let sys = build_a2_torus_system();
    let a2 = build_ideal_a2_lattice();
    let mut g = vec![0.0; a2.len()];
    let e_a2 = sys.energy_and_grad(&a2, TARGET_KAPPA, &mut g);
    assert!(NeumaierSum::dot(&g, &g).sqrt() < 1.0e-12);
    let expected_a2 = format!("\"a2_reference_energy\": {:.17e}", e_a2);
    assert!(raw.contains(&expected_a2), "receipt mismatch on {expected_a2}");
}
