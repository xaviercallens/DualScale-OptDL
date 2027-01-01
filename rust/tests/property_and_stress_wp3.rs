#![forbid(unsafe_code)]
//! Property-based, algebraic, symmetry, differential-geometric, and stress tests for `WP3` kernels.
//!
//! Covers 18 mathematical invariants across `compensated`, `interval`, `hessian_probe`, and `ewald_homotopy`.

use core::f64::consts::PI;
use dualscale_optdl_wp3::compensated::{quick_two_sum, two_prod, two_sum, DdReal, NeumaierSum};
use dualscale_optdl_wp3::ewald_homotopy::{
    build_a2_torus_system, build_ideal_a2_lattice, count_hexagonal_coordination_defects,
    generate_frustrated_initial_state, relax_fixed_kappa_budgeted, TARGET_KAPPA, TORUS_LX,
};
use dualscale_optdl_wp3::hessian_probe::{
    normalize_compensated, probe_yukawa_hessian_lanczos, project_out_translations_2d, Dual,
    PeriodicYukawa2D,
};
use dualscale_optdl_wp3::interval::{
    enclose_xy4_pitchfork_bifurcation, series_resistance_margin_iv, xy4_best_ising_score,
    xy4_maximize_planar_score, xy4_score, Iv,
};
use dualscale_optdl_wp3::SplitMix64;

#[test]
fn prop01_two_sum_and_quick_two_sum_exact_across_exponent_gaps() {
    let mut rng = SplitMix64::new(20261228);
    for k in 0..200 {
        let scale_a = 2.0_f64.powi((k as i32 % 41) - 20);
        let scale_b = 2.0_f64.powi(((7 * k) as i32 % 41) - 20);
        let a = rng.uniform(-1.0, 1.0) * scale_a;
        let b = rng.uniform(-1.0, 1.0) * scale_b;
        let (s, e) = two_sum(a, b);
        let lhs = DdReal::from_f64(a) + DdReal::from_f64(b);
        let rhs = DdReal::from_f64(s) + DdReal::from_f64(e);
        assert!((lhs - rhs).to_f64().abs() <= 1.0e-31 * (a.abs() + b.abs()).max(1.0));
        if a.abs() >= b.abs() {
            assert_eq!(quick_two_sum(a, b), (s, e));
        }
    }
}

#[test]
fn prop02_ddreal_106bit_difference_of_squares_and_distributivity() {
    let mut rng = SplitMix64::new(20261229);
    for _ in 0..100 {
        let x = DdReal::from_f64(1.0 + 1.0e-7 * rng.uniform(-1.0, 1.0));
        let y = DdReal::from_f64(2.0_f64.powi(-30) * rng.uniform(0.5, 1.5));
        let z = DdReal::from_f64(2.0_f64.powi(-28) * rng.uniform(-1.5, 1.5));

        // (x + y)^2 - (x - y)^2 == 4 * x * y to ~100 bits (where f64 loses ~30+ bits)
        let diff_sq = (x + y) * (x + y) - (x - y) * (x - y);
        let four_xy = DdReal::from_f64(4.0) * x * y;
        assert!((diff_sq - four_xy).to_f64().abs() <= 1.0e-29);

        // x * (y + z) == x * y + x * z
        let dist_err = (x * (y + z) - (x * y + x * z)).to_f64().abs();
        assert!(dist_err <= 1.0e-30);
    }
}

#[test]
fn prop03_ddreal_and_neumaier_dot_orthogonal_high_dynamic_range_cancellation() {
    // Exact orthogonal vectors: 3 overwritten indices (0, 31, 63) leave 61 unit entries -> 10^18 + 61 - 10^18 - 61 == 0
    let mut a = vec![1.0_f64; 64];
    let mut b = vec![1.0_f64; 64];
    a[0] = 1.0e9;
    b[0] = 1.0e9;
    a[31] = 1.0e9;
    b[31] = -1.0e9;
    a[63] = 61.0;
    b[63] = -1.0;
    assert_eq!(DdReal::dot_f64(&a, &b).to_f64(), 0.0);
    assert_eq!(NeumaierSum::dot(&a, &b), 0.0);

    let (p, e) = two_prod(1.0 + 2.0_f64.powi(-27), 1.0 - 2.0_f64.powi(-27));
    assert_eq!(p, 1.0);
    assert_eq!(e, -2.0_f64.powi(-54));
}

#[test]
fn prop04_iv_inclusion_monotonicity_and_subdistributivity() {
    let mut rng = SplitMix64::new(20261230);
    let contains_iv = |outer: Iv, inner: Iv| outer.lo <= inner.lo && inner.hi <= outer.hi;

    for _ in 0..200 {
        let a0 = rng.uniform(-5.0, 5.0);
        let a_rad = rng.uniform(0.05, 1.5);
        let b0 = rng.uniform(-5.0, 5.0);
        let b_rad = rng.uniform(0.05, 1.5);
        let a_big = Iv::new(a0 - a_rad, a0 + a_rad);
        let a_sub = Iv::new(a0 - 0.3 * a_rad, a0 + 0.2 * a_rad);
        let b_big = Iv::new(b0 - b_rad, b0 + b_rad);
        let b_sub = Iv::new(b0 - 0.25 * b_rad, b0 + 0.4 * b_rad);

        assert!(contains_iv(a_big + b_big, a_sub + b_sub));
        assert!(contains_iv(a_big - b_big, a_sub - b_sub));
        assert!(contains_iv(a_big * b_big, a_sub * b_sub));

        let c_pt = rng.uniform(-3.0, 3.0);
        let exact = a0 * (b0 + c_pt);
        let c_iv = Iv::new(c_pt - 0.2, c_pt + 0.2);
        assert!((a_big * (b_big + c_iv)).contains(exact));
        assert!((a_big * b_big + a_big * c_iv).contains(exact));
    }
}

#[test]
fn prop05_iv_sqr_and_pow4_eliminate_zero_crossing_negative_overestimation() {
    let mut rng = SplitMix64::new(20261231);
    for _ in 0..100 {
        let u = rng.uniform(0.01, 10.0);
        let v = rng.uniform(0.01, 10.0);
        let iv = Iv::new(-u, v);
        let sq = iv.sqr();
        let generic_mul = iv * iv;
        assert_eq!(sq.lo, 0.0);
        assert!(generic_mul.lo < 0.0);
        assert!(sq.hi <= generic_mul.hi);
        let p4 = iv.pow4();
        assert!(p4.lo <= 0.0 && p4.lo >= -1.0e-300);
    }
}

#[test]
fn prop06_iv_sqrt_sqr_roundtrip_enclosure_across_24_orders_of_magnitude() {
    let mut rng = SplitMix64::new(20261232);
    for k in -12..=12 {
        let x = (10.0_f64.powi(k)) * rng.uniform(0.5, 2.0);
        let p = Iv::point(x);
        assert!(p.sqrt().sqr().contains(x));
        assert!(p.sqr().sqrt().contains(x));
    }
}

#[test]
fn prop07_iv_from_i64_exact_within_53bits_and_conservative_above_53bits() {
    let exact_lim = 1_i64 << 53;
    let iv_exact = Iv::from_i64(exact_lim);
    assert_eq!(iv_exact.lo, iv_exact.hi);

    let unrepresentable_odd = (1_i64 << 53) + 1;
    let iv_wide = Iv::from_i64(unrepresentable_odd);
    assert!(iv_wide.lo < iv_wide.hi);
    assert!((iv_wide.lo as i128) <= (unrepresentable_odd as i128));
    assert!((unrepresentable_odd as i128) <= (iv_wide.hi as i128));
}

#[test]
fn prop08_xy4_pitchfork_bifurcation_encloses_exact_one_third() {
    let root = enclose_xy4_pitchfork_bifurcation();
    assert!(root.width() < 1.0e-14);
    let three = DdReal::from_f64(3.0);
    assert!((three * DdReal::from_f64(root.lo)).to_f64() < 1.0);
    assert!((three * DdReal::from_f64(root.hi)).to_f64() > 1.0);
}

#[test]
fn prop09_xy4_series_resistance_necessary_and_sufficient_across_50_random_weights() {
    let mut rng = SplitMix64::new(20261233);
    let mut above_cnt = 0usize;
    let mut below_cnt = 0usize;
    for _ in 0..50 {
        let w = [
            rng.uniform(0.15, 2.2),
            rng.uniform(0.15, 2.2),
            rng.uniform(0.15, 2.2),
            rng.uniform(0.08, 1.4),
        ];
        let margin = series_resistance_margin_iv(w);
        let ising = xy4_best_ising_score(w, PI);
        let (planar, _) = xy4_maximize_planar_score(w, PI);
        if margin.lo > 2.0e-3 {
            above_cnt += 1;
            assert!(planar > ising + 1.0e-7);
        } else if margin.hi < -2.0e-3 {
            below_cnt += 1;
            assert!((planar - ising).abs() <= 1.0e-9);
        }
    }
    assert!(above_cnt >= 10 && below_cnt >= 10);
}

#[test]
fn prop10_xy4_holonomy_periodicity_and_time_reversal_symmetry() {
    let mut rng = SplitMix64::new(20261234);
    for _ in 0..80 {
        let w = [
            rng.uniform(0.2, 2.0),
            rng.uniform(0.2, 2.0),
            rng.uniform(0.2, 2.0),
            rng.uniform(0.2, 2.0),
        ];
        let phi = rng.uniform(-PI, PI);
        let t = [
            rng.uniform(-PI, PI),
            rng.uniform(-PI, PI),
            rng.uniform(-PI, PI),
            rng.uniform(-PI, PI),
        ];
        let neg_t = [-t[0], -t[1], -t[2], -t[3]];
        let s0 = xy4_score(w, phi, t);
        assert!((xy4_score(w, phi + 2.0 * PI, t) - s0).abs() <= 1.0e-12);
        assert!((xy4_score(w, -phi, neg_t) - s0).abs() <= 1.0e-12);
    }
}

#[test]
fn prop11_dual_forward_ad_matches_4th_order_richardson_derivative() {
    let eval_dual = |r: Dual| -> Dual {
        let kap = Dual::constant(1.85);
        let rad = (r * r + Dual::constant(0.16)).sqrt();
        (-(kap * rad)).exp() / rad
    };
    let eval_f64 = |x: f64| -> f64 { eval_dual(Dual::constant(x)).val };

    for step_idx in 1..=20 {
        let x = 0.25 + 0.15 * (step_idx as f64);
        let d_exact = eval_dual(Dual::variable(x, 1.0)).dot;
        let h = 5.0e-4;
        let rich = (-eval_f64(x + 2.0 * h) + 8.0 * eval_f64(x + h)
            - 8.0 * eval_f64(x - h) + eval_f64(x - 2.0 * h))
            / (12.0 * h);
        assert!((d_exact - rich).abs() <= 1.0e-11);
    }
}

#[test]
fn prop12_periodic_yukawa_hessian_symmetry_and_central_fd_consistency() {
    let sys = PeriodicYukawa2D::new(10, 4.5, 4.2, 3.6);
    let mut rng = SplitMix64::new(20261235);
    let pos: Vec<f64> = (0..20).map(|i| 0.4 * (i as f64) + rng.uniform(-0.08, 0.08)).collect();

    let mut hu = vec![0.0; 20];
    let mut hv = vec![0.0; 20];
    let mut gp = vec![0.0; 20];
    let mut gm = vec![0.0; 20];
    let eps = 1.0e-6;

    for _ in 0..12 {
        let u: Vec<f64> = (0..20).map(|_| rng.standard_normal()).collect();
        let v: Vec<f64> = (0..20).map(|_| rng.standard_normal()).collect();
        sys.hessian_vec_prod(&pos, &u, 1.7, &mut hu);
        sys.hessian_vec_prod(&pos, &v, 1.7, &mut hv);
        let u_hv = NeumaierSum::dot(&u, &hv);
        let hu_v = NeumaierSum::dot(&hu, &v);
        assert!((u_hv - hu_v).abs() <= 1.0e-10 * u_hv.abs().max(1.0));

        let pos_p: Vec<f64> = pos.iter().zip(&v).map(|(p, dv)| p + eps * dv).collect();
        let pos_m: Vec<f64> = pos.iter().zip(&v).map(|(p, dv)| p - eps * dv).collect();
        sys.energy_and_grad(&pos_p, 1.7, &mut gp);
        sys.energy_and_grad(&pos_m, 1.7, &mut gm);
        for d in 0..20 {
            let fd = (gp[d] - gm[d]) / (2.0 * eps);
            assert!((hv[d] - fd).abs() <= 1.0e-6 * hv[d].abs().max(1.0));
        }
    }
}

#[test]
fn prop13_periodic_yukawa_mirror_lattice_shift_and_particle_swap_invariance() {
    let sys = PeriodicYukawa2D::new(8, 4.0, 3.8, 3.2);
    let mut rng = SplitMix64::new(20261236);
    let pos: Vec<f64> = (0..16).map(|_| rng.uniform(0.1, 3.5)).collect();
    let mut g0 = vec![0.0; 16];
    let e0 = sys.energy_and_grad(&pos, 2.1, &mut g0);

    // Mirror X + torus lattice shift (+L_x, -2*L_y) + swap particles 0 and 5
    let mut trans = pos.clone();
    for i in 0..8 {
        trans[2 * i] = (sys.lx - trans[2 * i]) + sys.lx;
        trans[2 * i + 1] -= 2.0 * sys.ly;
    }
    trans.swap(0, 10);
    trans.swap(1, 11);

    let mut gt = vec![0.0; 16];
    let et = sys.energy_and_grad(&trans, 2.1, &mut gt);
    assert!((et - e0).abs() <= 1.0e-12);
    assert!((gt[0] - (-g0[10])).abs() <= 1.0e-11);
    assert!((gt[1] - g0[11]).abs() <= 1.0e-11);
}

#[test]
fn prop14_periodic_yukawa_energy_strictly_decreases_with_screening_kappa() {
    let sys = build_a2_torus_system();
    let pos = generate_frustrated_initial_state(20261228, 0);
    let mut g = vec![0.0; pos.len()];
    let e_low = sys.energy_and_grad(&pos, 0.8, &mut g);
    let e_mid = sys.energy_and_grad(&pos, 2.0, &mut g);
    let e_high = sys.energy_and_grad(&pos, 3.5, &mut g);
    assert!(e_low > e_mid && e_mid > e_high && e_high > 0.0);
}

#[test]
fn prop15_ideal_a2_crystal_is_defect_free_stationary_and_stiff() {
    let sys = build_a2_torus_system();
    let a2 = build_ideal_a2_lattice();
    assert_eq!(count_hexagonal_coordination_defects(&sys, &a2), 0);

    let mut grad = vec![0.0; a2.len()];
    let e_a2 = sys.energy_and_grad(&a2, TARGET_KAPPA, &mut grad);
    let gnorm = NeumaierSum::dot(&grad, &grad).sqrt();
    assert!(e_a2 > 0.0);
    assert!(gnorm <= 1.0e-12);

    let rep = probe_yukawa_hessian_lanczos(&sys, &a2, TARGET_KAPPA, 10, 20261228);
    assert!(rep.lambda_min_proj > 0.1);
}

#[test]
fn prop16_translation_projection_idempotence_orthogonality_and_pythagoras() {
    let mut rng = SplitMix64::new(20261237);
    let orig: Vec<f64> = (0..36).map(|_| rng.uniform(-4.0, 7.0)).collect();
    let mut pv = orig.clone();
    project_out_translations_2d(&mut pv);
    let mut ppv = pv.clone();
    project_out_translations_2d(&mut ppv);

    let mut sx = 0.0;
    let mut sy = 0.0;
    for i in 0..18 {
        assert!((pv[2 * i] - ppv[2 * i]).abs() <= 1.0e-14);
        assert!((pv[2 * i + 1] - ppv[2 * i + 1]).abs() <= 1.0e-14);
        sx += pv[2 * i];
        sy += pv[2 * i + 1];
    }
    assert!(sx.abs() <= 1.0e-13 && sy.abs() <= 1.0e-13);

    let diff: Vec<f64> = orig.iter().zip(&pv).map(|(a, b)| a - b).collect();
    let n_orig = NeumaierSum::dot(&orig, &orig);
    let n_sum = NeumaierSum::dot(&pv, &pv) + NeumaierSum::dot(&diff, &diff);
    assert!((n_orig - n_sum).abs() <= 1.0e-11);
}

#[test]
fn prop17_lanczos_budget_accounting_unit_direction_and_rayleigh_consistency() {
    let sys = build_a2_torus_system();
    let pos = generate_frustrated_initial_state(20261228, 2);
    let rep = probe_yukawa_hessian_lanczos(&sys, &pos, TARGET_KAPPA, 8, 20261238);
    assert_eq!(rep.budget_units_charged, 2 * rep.hvp_calls);
    assert!(rep.hvp_calls >= 8 && rep.hvp_calls <= 9);

    let mut u = rep.unstable_direction.clone();
    let norm_u = normalize_compensated(&mut u);
    assert!((norm_u - 1.0).abs() <= 1.0e-12);

    let mut hu = vec![0.0; u.len()];
    sys.hessian_vec_prod(&pos, &rep.unstable_direction, TARGET_KAPPA, &mut hu);
    project_out_translations_2d(&mut hu);
    let rq = NeumaierSum::dot(&rep.unstable_direction, &hu);
    assert!((rq - rep.rayleigh_quotient_min).abs() <= 1.0e-10);
}

#[test]
fn prop18_relax_fixed_kappa_zero_and_small_budget_caps_and_torus_bounds() {
    let sys = build_a2_torus_system();
    let mut pos0 = generate_frustrated_initial_state(20261228, 3);
    let mut none_rng: Option<SplitMix64> = None;
    let (_, _, u0) = relax_fixed_kappa_budgeted(&sys, &mut pos0, TARGET_KAPPA, 0, 0.0, &mut none_rng);
    assert_eq!(u0, 0);

    let (_, _, u1) = relax_fixed_kappa_budgeted(&sys, &mut pos0, TARGET_KAPPA, 1, 0.0, &mut none_rng);
    assert_eq!(u1, 1);

    let (_, _, u12) = relax_fixed_kappa_budgeted(&sys, &mut pos0, TARGET_KAPPA, 12, 0.0, &mut none_rng);
    assert!(u12 <= 12);
    sys.wrap_positions(&mut pos0);
    for i in 0..sys.n_particles {
        assert!(pos0[2 * i] >= 0.0 && pos0[2 * i] < TORUS_LX);
        assert!(pos0[2 * i + 1] >= 0.0);
    }
}

#[test]
fn prop19_v2_outward_ulp_rounding_kills_add_sub_mul_div_sqr_sqrt_mutants() {
    // Claude Code V2 / V2C Consigne A.2: every single outward-rounding site (`.next_down()` and `.next_up()`)
    // across `add`, `sub`, `mul`, `div`, `sqr` (pos/neg/zero-crossing), and `sqrt` must be necessary and tested.
    let tiny = 2.0_f64.powi(-54);
    let ulp1 = 2.0_f64.powi(-52);
    assert_eq!(1.0_f64 + tiny, 1.0_f64);

    // 1. Add (lo & hi)
    let add_hi = Iv::point(1.0) + Iv::point(tiny);
    assert!(add_hi.hi - 1.0 >= ulp1, "Iv::add failed to round hi outward above 1 + 2^-54");
    assert!((DdReal::from_f64(add_hi.hi) - (DdReal::from_f64(1.0) + DdReal::from_f64(tiny))).to_f64() > 0.0);
    let add_lo = Iv::point(-1.0) + Iv::point(-tiny);
    assert!(add_lo.lo + 1.0 <= -ulp1, "Iv::add failed to round lo outward below -1 - 2^-54");
    assert!((DdReal::from_f64(add_lo.lo) - (DdReal::from_f64(-1.0) + DdReal::from_f64(-tiny))).to_f64() < 0.0);

    // 2. Sub (lo & hi)
    let sub_hi = Iv::point(1.0) - Iv::point(-tiny);
    let sub_lo = Iv::point(-1.0) - Iv::point(tiny);
    assert!(sub_hi.hi - 1.0 >= ulp1 && sub_lo.lo + 1.0 <= -ulp1);

    // 3. Mul (lo & hi) and Sqr (all 3 branches: lo >= 0, hi <= 0, and lo < 0 < hi)
    // x = 1 + 2^-27 => x^2 = 1 + 2^-26 + 2^-54 rounds DOWN in f64 (tests hi .next_up())
    let x = 1.0_f64 + 2.0_f64.powi(-27);
    let exact_x2 = DdReal::from_f64(x) * DdReal::from_f64(x);
    assert!((DdReal::from_f64(x * x) - exact_x2).to_f64() < 0.0);
    // y = 1 + 5*2^-28 => y^2 = 1 + 5*2^-27 + 1.5625*2^-52 rounds UP in f64 (tests lo .next_down())
    let y = 1.0_f64 + 5.0 * 2.0_f64.powi(-28);
    let exact_y2 = DdReal::from_f64(y) * DdReal::from_f64(y);
    assert!((DdReal::from_f64(y * y) - exact_y2).to_f64() > 0.0);

    let mul_pos = Iv::point(x) * Iv::point(x);
    let mul_neg = Iv::point(x) * Iv::point(-x);
    assert!((DdReal::from_f64(mul_pos.hi) - exact_x2).to_f64() > 0.0);
    assert!((DdReal::from_f64(mul_neg.lo) + exact_x2).to_f64() < 0.0);

    let sqr_pos_hi = Iv::point(x).sqr();
    let sqr_pos_lo = Iv::point(y).sqr();
    assert!((DdReal::from_f64(sqr_pos_hi.hi) - exact_x2).to_f64() > 0.0);
    assert!((DdReal::from_f64(sqr_pos_lo.lo) - exact_y2).to_f64() < 0.0);

    let sqr_neg_hi = Iv::point(-x).sqr();
    let sqr_neg_lo = Iv::point(-y).sqr();
    assert!((DdReal::from_f64(sqr_neg_hi.hi) - exact_x2).to_f64() > 0.0);
    assert!((DdReal::from_f64(sqr_neg_lo.lo) - exact_y2).to_f64() < 0.0);

    let sqr_cross = Iv::new(-x, 0.5).sqr();
    assert_eq!(sqr_cross.lo, 0.0);
    assert!((DdReal::from_f64(sqr_cross.hi) - exact_x2).to_f64() > 0.0);

    // 4. Div (lo & hi): 1/3 rounds DOWN in f64 (tests hi .next_up()); -1/3 rounds UP in f64 (tests lo .next_down())
    let third_pos = Iv::ratio(1, 3);
    let third_neg = Iv::ratio(-1, 3);
    assert!((DdReal::from_f64(3.0) * DdReal::from_f64(third_pos.hi) - DdReal::from_f64(1.0)).to_f64() > 0.0);
    assert!((DdReal::from_f64(3.0) * DdReal::from_f64(third_neg.lo) + DdReal::from_f64(1.0)).to_f64() < 0.0);

    // 5. Sqrt (lo & hi):
    // u = 1 + 2^-52 => u.sqrt() = 1.0 rounds DOWN in f64 (tests hi .next_up())
    let u = 1.0_f64 + ulp1;
    assert_eq!(u.sqrt(), 1.0_f64);
    let rt_hi = Iv::point(u).sqrt();
    assert!((DdReal::from_f64(rt_hi.hi) * DdReal::from_f64(rt_hi.hi) - DdReal::from_f64(u)).to_f64() > 0.0);
    // v = 1 + 2^-50 => v.sqrt() = 1 + 2^-51 whose exact square is 1 + 2^-50 + 2^-102 > v (rounds UP in f64, tests lo .next_down())
    let v = 1.0_f64 + 2.0_f64.powi(-50);
    assert!((DdReal::from_f64(v.sqrt()) * DdReal::from_f64(v.sqrt()) - DdReal::from_f64(v)).to_f64() > 0.0);
    let rt_lo = Iv::point(v).sqrt();
    assert!((DdReal::from_f64(rt_lo.lo) * DdReal::from_f64(rt_lo.lo) - DdReal::from_f64(v)).to_f64() < 0.0);

    // 6. Width (.next_up()): 1.0 - (-2^-54) == 1.0 in nearest-even f64, so Iv::width must round outward >= 1 + 2^-52
    let w_iv = Iv::new(-tiny, 1.0_f64);
    assert!(w_iv.width() - 1.0_f64 >= ulp1, "Iv::width failed to round hi - lo outward above 1 + 2^-54");
    assert!((DdReal::from_f64(w_iv.width()) - (DdReal::from_f64(1.0) - DdReal::from_f64(-tiny))).to_f64() > 0.0);
}

