#![forbid(unsafe_code)]
//! Comprehensive unit test suite for WP3 numerical kernels (`compensated`, `interval`, `hessian_probe`, `SplitMix64`).

use dualscale_optdl_wp3::compensated::{
    build_oro_cancellation_sequence, quick_two_sum, two_prod, two_sum, DdReal, NeumaierSum,
};
use dualscale_optdl_wp3::ewald_homotopy::count_hexagonal_coordination_defects;
use dualscale_optdl_wp3::hessian_probe::{
    jacobi_symmetric_eigen, normalize_compensated, project_out_translations_2d, Dual,
    PeriodicYukawa2D,
};
use dualscale_optdl_wp3::interval::{xy4_score, Iv};
use dualscale_optdl_wp3::SplitMix64;

#[test]
fn test_two_sum_exact_error_free_identity() {
    let mut rng = SplitMix64::new(20261228);
    for k in 0..200 {
        let scale_a = 2.0_f64.powi((k % 60) as i32 - 30);
        let scale_b = 2.0_f64.powi(((k * 7) % 60) as i32 - 30);
        let a = rng.uniform(-1.0, 1.0) * scale_a;
        let b = rng.uniform(-1.0, 1.0) * scale_b;
        let (s, e) = two_sum(a, b);
        let lhs = DdReal::from_f64(s) + DdReal::from_f64(e);
        let rhs = DdReal::from_f64(a) + DdReal::from_f64(b);
        assert_eq!(lhs, rhs, "two_sum error-free identity failed at k={k}");
    }

    let (qs, qe) = quick_two_sum(1.0e12, 3.5e-5);
    assert_eq!(
        DdReal::from_f64(qs) + DdReal::from_f64(qe),
        DdReal::from_f64(1.0e12) + DdReal::from_f64(3.5e-5)
    );
}

#[test]
fn test_two_prod_exact_fma_identity_beyond_53_bits() {
    // a = 1 + 2^-27, b = 1 + 2^-28 -> a * b = 1 + 2^-27 + 2^-28 + 2^-55 (requires 56 bits!)
    let p27 = f64::from_bits((1023u64 - 27) << 52);
    let p28 = f64::from_bits((1023u64 - 28) << 52);
    let p55 = f64::from_bits((1023u64 - 55) << 52);
    let a = 1.0 + p27;
    let b = 1.0 + p28;
    let (p, e) = two_prod(a, b);
    assert_eq!(p, 1.0 + p27 + p28);
    assert_eq!(e, p55);
}

#[test]
fn test_ddreal_algebraic_ring_laws_and_permutation_invariance() {
    // (1 + 2^-45) * (1 - 2^-45) - 1 == -2^-90 (completely invisible to 53-bit f64, exact in 106-bit DdReal!)
    let p45 = f64::from_bits((1023u64 - 45) << 52);
    let p90 = f64::from_bits((1023u64 - 90) << 52);
    let one = DdReal::ONE;
    let u = one + DdReal::from_f64(p45);
    let v = one - DdReal::from_f64(p45);
    let diff = (u * v) - one;
    assert_eq!(diff.to_f64(), -p90);

    // Additive inverse and +=
    let mut x = DdReal::from_f64(1.0e18) + DdReal::from_f64(2.5e-10);
    let orig = x;
    x += DdReal::from_f64(-1.0e18);
    assert!((x.to_f64() - 2.5e-10).abs() < 1.0e-25);
    assert_eq!((orig + (-orig)).to_f64(), 0.0);

    // Permutation invariance on ill-conditioned 1024-term ORO cancellation sequence
    let (seq, exact) = build_oro_cancellation_sequence();
    let mut perm = seq.clone();
    let mut rng = SplitMix64::new(999);
    for _trial in 0..10 {
        // Fisher-Yates shuffle
        for i in (1..perm.len()).rev() {
            let j = (rng.next_u64() as usize) % (i + 1);
            perm.swap(i, j);
        }
        let s_perm = DdReal::sum_f64_slice(&perm);
        let rel_err = ((s_perm - exact).to_f64() / exact.to_f64()).abs();
        assert!(
            rel_err <= 1.0e-28,
            "DdReal permutation rel_err {rel_err} exceeded 1e-28"
        );
    }
}

#[test]
fn test_neumaier_vs_naive_alternating_cancellation() {
    let mut xs = Vec::with_capacity(1002);
    xs.push(1.0e16);
    for _ in 0..1000 {
        xs.push(1.0);
    }
    xs.push(-1.0e16);

    let naive: f64 = xs.iter().copied().sum();
    let neu = NeumaierSum::sum_slice(&xs);
    assert_eq!(naive, 0.0);
    assert_eq!(neu, 1000.0);
}

#[test]
fn test_iv_inclusion_monotonicity_across_all_ops() {
    let mut rng = SplitMix64::new(20261228);
    for _ in 0..300 {
        let a1 = rng.uniform(-5.0, 5.0);
        let a2 = a1 + rng.uniform(0.0, 2.0);
        let b1 = rng.uniform(-5.0, 5.0);
        let b2 = b1 + rng.uniform(0.0, 2.0);
        let iv_a = Iv::new(a1, a2);
        let iv_b = Iv::new(b1, b2);

        let a = rng.uniform(a1, a2);
        let b = rng.uniform(b1, b2);

        assert!((iv_a + iv_b).contains(a + b));
        assert!((iv_a - iv_b).contains(a - b));
        assert!((iv_a * iv_b).contains(a * b));
        assert!((-iv_a).contains(-a));
        assert!(iv_a.sqr().contains(a * a));
        assert!(iv_a.pow4().contains((a * a) * (a * a)));

        // Strictly positive interval for division and sqrt
        let p1 = rng.uniform(0.25, 4.0);
        let p2 = p1 + rng.uniform(0.01, 1.5);
        let iv_p = Iv::new(p1, p2);
        let p = rng.uniform(p1, p2);
        assert!((iv_a / iv_p).contains(a / p));
        assert!(iv_p.sqrt().contains(p.sqrt()));
    }
}

#[test]
fn test_iv_sqr_zero_straddling_and_large_i64_enclosure() {
    let z = Iv::new(-3.0, 2.0).sqr();
    assert_eq!(z.lo, 0.0);
    assert!(z.hi >= 9.0);
    assert!(z.contains(0.0) && z.contains(9.0));

    // Exact integer <= 2^53
    let exact_i = Iv::from_i64(1_000_000_007);
    assert_eq!(exact_i.lo, exact_i.hi);

    // Unrepresentable odd integer > 2^53: 2^54 + 1 must widen conservatively so lo < hi
    let big = (1i64 << 54) + 1;
    let iv_big = Iv::from_i64(big);
    assert!(iv_big.lo < iv_big.hi);
    assert!((iv_big.lo as i128) <= (big as i128) && (big as i128) <= (iv_big.hi as i128));
}

#[test]
#[should_panic(expected = "division by interval containing zero")]
fn test_iv_div_panics_on_zero_spanning_interval() {
    let _ = Iv::from_i64(1) / Iv::new(-0.1, 0.2);
}

#[test]
#[should_panic(expected = "Iv::sqrt domain error")]
fn test_iv_sqrt_panics_on_negative_lower_bound() {
    let _ = Iv::new(-1.0e-12, 1.0).sqrt();
}

#[test]
#[should_panic(expected = "invalid interval")]
fn test_iv_new_panics_on_inverted_bounds() {
    let _ = Iv::new(2.0, 1.0);
}

#[test]
fn test_xy4_global_u1_rotation_invariance() {
    let w = [0.9, 1.2, 0.7, 0.45];
    let phi = 2.1;
    let theta = [0.15, -0.8, 1.4, 2.3];
    let base = xy4_score(w, phi, theta);
    for k in 1..20 {
        let shift = 0.37 * (k as f64);
        let shifted = [
            theta[0] + shift,
            theta[1] + shift,
            theta[2] + shift,
            theta[3] + shift,
        ];
        assert!((xy4_score(w, phi, shifted) - base).abs() <= 1.0e-14);
    }
}

#[test]
fn test_dual_number_chain_rule_identities() {
    // f(x) = exp(-2 * sqrt(x)) / sqrt(x) at x = 2.25 (sqrt(x) = 1.5)
    let x0 = 2.25_f64;
    let x = Dual::variable(x0, 1.0);
    let r = x.sqrt();
    let f = (-(Dual::constant(2.0) * r)).exp() / r;

    let r0 = x0.sqrt();
    let f_exact = (-2.0 * r0).exp() / r0;
    // df/dr = -exp(-2r)*(2/r + 1/r^2), dr/dx = 1/(2r)
    let df_dx_exact = -(-2.0 * r0).exp() * (2.0 / r0 + 1.0 / (r0 * r0)) / (2.0 * r0);
    assert!((f.val - f_exact).abs() <= 1.0e-15);
    assert!((f.dot - df_dx_exact).abs() <= 1.0e-15);
}

#[test]
fn test_jacobi_symmetric_eigen_spectral_reconstruction_and_orthonormality() {
    let mut rng = SplitMix64::new(123456);

    // 1. 12x12 symmetric tridiagonal matrix (exact Lanczos T_m domain)
    let m_tri = 12usize;
    let mut tri = vec![vec![0.0; m_tri]; m_tri];
    for i in 0..m_tri {
        tri[i][i] = rng.uniform(-3.0, 3.0);
        if i + 1 < m_tri {
            let b = rng.uniform(0.05, 1.5);
            tri[i][i + 1] = b;
            tri[i + 1][i] = b;
        }
    }

    // 2. 16x16 dense symmetric matrix (120 off-diagonals -> full machine-precision convergence)
    let m_dense = 16usize;
    let mut dense = vec![vec![0.0; m_dense]; m_dense];
    for i in 0..m_dense {
        for j in i..m_dense {
            let v = rng.uniform(-2.0, 2.0);
            dense[i][j] = v;
            dense[j][i] = v;
        }
    }

    for a in [&tri, &dense] {
        let m = a.len();
        let (evals, evecs) = jacobi_symmetric_eigen(a);
        for k in 0..(m - 1) {
            assert!(evals[k] <= evals[k + 1] + 1.0e-14);
        }
        for i in 0..m {
            for j in 0..m {
                let mut dot_ij = 0.0;
                let mut recon_ij = 0.0;
                for k in 0..m {
                    dot_ij += evecs[k][i] * evecs[k][j];
                    recon_ij += evecs[i][k] * evals[k] * evecs[j][k];
                }
                let target_ortho = if i == j { 1.0 } else { 0.0 };
                assert!((dot_ij - target_ortho).abs() <= 1.0e-13);
                assert!((recon_ij - a[i][j]).abs() <= 1.0e-12);
            }
        }
    }
}

#[test]
fn test_periodic_yukawa_translation_zero_modes_in_hessian_kernel() {
    let n = 16usize;
    let sys = PeriodicYukawa2D::new(n, 5.0, 5.0, 2.3);
    let mut rng = SplitMix64::new(77);
    let pos: Vec<f64> = (0..(2 * n)).map(|_| rng.uniform(0.0, 5.0)).collect();

    let mut ex = vec![0.0; 2 * n];
    let mut ey = vec![0.0; 2 * n];
    for i in 0..n {
        ex[2 * i] = 1.0;
        ey[2 * i + 1] = 1.0;
    }
    normalize_compensated(&mut ex);
    normalize_compensated(&mut ey);

    let mut hv_x = vec![0.0; 2 * n];
    let mut hv_y = vec![0.0; 2 * n];
    sys.hessian_vec_prod(&pos, &ex, 1.8, &mut hv_x);
    sys.hessian_vec_prod(&pos, &ey, 1.8, &mut hv_y);

    let norm_hx = NeumaierSum::dot(&hv_x, &hv_x).sqrt();
    let norm_hy = NeumaierSum::dot(&hv_y, &hv_y).sqrt();
    assert!(norm_hx <= 1.0e-13, "||H e_x|| = {norm_hx} must vanish");
    assert!(norm_hy <= 1.0e-13, "||H e_y|| = {norm_hy} must vanish");

    let mut mixed = ex.clone();
    for d in 0..(2 * n) {
        mixed[d] = 3.0 * ex[d] - 2.0 * ey[d];
    }
    project_out_translations_2d(&mut mixed);
    assert!(NeumaierSum::dot(&mixed, &mixed).sqrt() <= 1.0e-15);
}

#[test]
fn test_periodic_yukawa_c2_continuity_at_cutoff_and_torus_wrap() {
    let sys = PeriodicYukawa2D::new(2, 6.0, 6.0, 2.5);
    let kappa = 1.7_f64;

    // Approach cutoff r = 2.5 from inside (2.5 - 1e-4, cubic residual ~1e-13 >> f64 ULP) vs outside (2.5 + 1e-4)
    let pos_in = [1.0, 1.0, 1.0 + (2.5 - 1.0e-4), 1.0];
    let pos_out = [1.0, 1.0, 1.0 + (2.5 + 1.0e-4), 1.0];
    let mut g_in = [0.0; 4];
    let mut g_out = [0.0; 4];
    let e_in = sys.energy_and_grad(&pos_in, kappa, &mut g_in);
    let e_out = sys.energy_and_grad(&pos_out, kappa, &mut g_out);
    assert_eq!(e_out, 0.0);
    assert!(e_in > 0.0 && e_in < 1.0e-11, "unexpected e_in near Rc: {e_in}");
    assert!(g_in[0].abs() < 1.0e-7 && g_out[0] == 0.0);

    let v = [1.0, 0.0, -1.0, 0.0];
    let mut hv_in = [0.0; 4];
    sys.hessian_vec_prod(&pos_in, &v, kappa, &mut hv_in);
    assert!(hv_in[0].abs() < 1.0e-3, "C2 second derivative jump at Rc: {}", hv_in[0]);

    // Periodic boundary wrap invariance: shifting all coordinates by (+5.95, +5.95) crosses L=6.0 seamlessly
    let p_base = [0.10, 0.20, 1.15, 0.95];
    let p_wrap = [0.10 + 5.95, 0.20 + 5.95, 1.15 + 5.95, 0.95 + 5.95];
    let mut gb = [0.0; 4];
    let mut gw = [0.0; 4];
    let eb = sys.energy_and_grad(&p_base, kappa, &mut gb);
    let ew = sys.energy_and_grad(&p_wrap, kappa, &mut gw);
    assert!((eb - ew).abs() <= 1.0e-14);
    for d in 0..4 {
        assert!((gb[d] - gw[d]).abs() <= 1.0e-14);
    }
    assert_eq!(
        count_hexagonal_coordination_defects(&sys, &p_base),
        count_hexagonal_coordination_defects(&sys, &p_wrap)
    );
}

#[test]
fn test_splitmix64_uniform_moments_and_bounds() {
    let mut rng = SplitMix64::new(20261228);
    let n = 10_000usize;
    let mut sum = 0.0;
    let mut sum_sq = 0.0;
    for _ in 0..n {
        let u = rng.uniform(-2.0, 4.0);
        assert!((-2.0..4.0).contains(&u));
        sum += u;
        let z = rng.standard_normal();
        sum_sq += z * z;
    }
    let mean_u = sum / (n as f64);
    let var_z = sum_sq / (n as f64);
    assert!((mean_u - 1.0).abs() < 0.08, "Uniform(-2,4) mean drift: {mean_u}");
    assert!((var_z - 1.0).abs() < 0.06, "Normal(0,1) second moment drift: {var_z}");
}
