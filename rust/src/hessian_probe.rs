//! Forward-mode dual-number directional HVP and translation-projected Lanczos Hessian probe.

use crate::compensated::NeumaierSum;
use crate::SplitMix64;
use core::ops::{Add, Div, Mul, Neg, Sub};

/// First-order forward-mode dual number `val + eps * dot` (`eps^2 = 0`).
#[derive(Clone, Copy, Debug, Default)]
pub struct Dual {
    pub val: f64,
    pub dot: f64,
}

impl Dual {
    #[inline]
    pub fn constant(val: f64) -> Self {
        Self { val, dot: 0.0 }
    }

    #[inline]
    pub fn variable(val: f64, dot: f64) -> Self {
        Self { val, dot }
    }

    #[inline]
    pub fn sqrt(self) -> Self {
        let s = self.val.sqrt();
        Self {
            val: s,
            dot: if s > 0.0 { self.dot / (2.0 * s) } else { 0.0 },
        }
    }

    #[inline]
    pub fn exp(self) -> Self {
        let e = self.val.exp();
        Self {
            val: e,
            dot: e * self.dot,
        }
    }
}

impl Neg for Dual {
    type Output = Self;
    #[inline]
    fn neg(self) -> Self {
        Self {
            val: -self.val,
            dot: -self.dot,
        }
    }
}

impl Add for Dual {
    type Output = Self;
    #[inline]
    fn add(self, rhs: Self) -> Self {
        Self {
            val: self.val + rhs.val,
            dot: self.dot + rhs.dot,
        }
    }
}

impl Sub for Dual {
    type Output = Self;
    #[inline]
    fn sub(self, rhs: Self) -> Self {
        Self {
            val: self.val - rhs.val,
            dot: self.dot - rhs.dot,
        }
    }
}

impl Mul for Dual {
    type Output = Self;
    #[inline]
    fn mul(self, rhs: Self) -> Self {
        Self {
            val: self.val * rhs.val,
            dot: self.val * rhs.dot + self.dot * rhs.val,
        }
    }
}

impl Div for Dual {
    type Output = Self;
    #[inline]
    fn div(self, rhs: Self) -> Self {
        let inv = 1.0 / rhs.val;
        Self {
            val: self.val * inv,
            dot: (self.dot * rhs.val - self.val * rhs.dot) * (inv * inv),
        }
    }
}

/// 2D periodic screened Yukawa system with `C^2`-smooth Taylor-shifted cutoff at `rc < min(lx, ly)`.
///
/// Pair potential for `0 < r < rc`:
/// `psi_kappa(r) = phi(r) - phi(rc) - (r - rc) * phi'(rc) - 0.5 * (r - rc)^2 * phi''(rc)`,
/// where `phi(r) = exp(-kappa * r) / r`.
/// Summed over `3 x 3` periodic image shifts `(ix, iy) in {-1, 0, 1}^2` on `[0, lx) x [0, ly)`.
#[derive(Clone, Copy, Debug)]
pub struct PeriodicYukawa2D {
    pub n_particles: usize,
    pub lx: f64,
    pub ly: f64,
    pub rc: f64,
}

impl PeriodicYukawa2D {
    pub fn new(n_particles: usize, lx: f64, ly: f64, rc: f64) -> Self {
        assert!(
            rc < lx.min(ly),
            "rc={} must be strictly less than min(lx, ly)={} for exact 3x3 image sum",
            rc,
            lx.min(ly)
        );
        Self {
            n_particles,
            lx,
            ly,
            rc,
        }
    }

    #[inline]
    pub fn wrap_positions(&self, pos: &mut [f64]) {
        assert_eq!(pos.len(), 2 * self.n_particles);
        for i in 0..self.n_particles {
            pos[2 * i] = pos[2 * i].rem_euclid(self.lx);
            pos[2 * i + 1] = pos[2 * i + 1].rem_euclid(self.ly);
        }
    }

    #[inline]
    fn cutoff_constants(&self, kappa: f64) -> (f64, f64, f64) {
        let rc = self.rc;
        let inv_rc = 1.0 / rc;
        let e = (-kappa * rc).exp();
        let phi_rc = e * inv_rc;
        let dphi_rc = -e * (kappa * inv_rc + inv_rc * inv_rc);
        let d2phi_rc = e * (kappa * kappa * inv_rc + 2.0 * kappa * inv_rc * inv_rc + 2.0 * inv_rc.powi(3));
        (phi_rc, dphi_rc, d2phi_rc)
    }

    /// Compute total energy `E(pos)` (using Neumaier compensated summation) and gradient `grad = dE/dpos`.
    /// Costs **1** force-equivalent evaluation unit.
    pub fn energy_and_grad(&self, pos: &[f64], kappa: f64, grad_out: &mut [f64]) -> f64 {
        let n = self.n_particles;
        assert_eq!(pos.len(), 2 * n);
        assert_eq!(grad_out.len(), 2 * n);
        grad_out.fill(0.0);

        let mut wrapped = pos.to_vec();
        self.wrap_positions(&mut wrapped);

        let (phi_rc, dphi_rc, d2phi_rc) = self.cutoff_constants(kappa);
        let rc = self.rc;
        let rc2 = rc * rc;
        let mut e_acc = NeumaierSum::new();

        for i in 0..n {
            let xi = wrapped[2 * i];
            let yi = wrapped[2 * i + 1];
            for j in (i + 1)..n {
                let dx0 = xi - wrapped[2 * j];
                let dy0 = yi - wrapped[2 * j + 1];
                for ix in -1..=1 {
                    let dx = dx0 + (ix as f64) * self.lx;
                    if dx.abs() >= rc {
                        continue;
                    }
                    for iy in -1..=1 {
                        let dy = dy0 + (iy as f64) * self.ly;
                        if dy.abs() >= rc {
                            continue;
                        }
                        let r2 = dx * dx + dy * dy;
                        if r2 >= rc2 {
                            continue;
                        }
                        let r = r2.sqrt().max(1.0e-12);
                        let inv_r = 1.0 / r;
                        let exp_kr = (-kappa * r).exp();
                        let phi = exp_kr * inv_r;
                        let dphi = -exp_kr * (kappa * inv_r + inv_r * inv_r);
                        let dr = r - rc;

                        let psi = phi - phi_rc - dr * dphi_rc - 0.5 * dr * dr * d2phi_rc;
                        let dpsi = dphi - dphi_rc - dr * d2phi_rc;
                        let scale = dpsi * inv_r;

                        e_acc.add(psi);
                        let gx = scale * dx;
                        let gy = scale * dy;
                        grad_out[2 * i] += gx;
                        grad_out[2 * i + 1] += gy;
                        grad_out[2 * j] -= gx;
                        grad_out[2 * j + 1] -= gy;
                    }
                }
            }
        }
        e_acc.total()
    }

    /// Exact forward-mode dual-number Hessian-vector product `hv_out = (d^2 E / dpos^2) * v`.
    /// Costs **2** force-equivalent evaluation units.
    pub fn hessian_vec_prod(&self, pos: &[f64], v: &[f64], kappa: f64, hv_out: &mut [f64]) {
        let n = self.n_particles;
        assert_eq!(pos.len(), 2 * n);
        assert_eq!(v.len(), 2 * n);
        assert_eq!(hv_out.len(), 2 * n);
        hv_out.fill(0.0);

        let mut wrapped = pos.to_vec();
        self.wrap_positions(&mut wrapped);

        let (_phi_rc, dphi_rc, d2phi_rc) = self.cutoff_constants(kappa);
        let rc = self.rc;
        let rc2 = rc * rc;
        let c_dphi_rc = Dual::constant(dphi_rc);
        let c_d2phi_rc = Dual::constant(d2phi_rc);
        let c_rc = Dual::constant(rc);
        let c_kappa = Dual::constant(kappa);

        for i in 0..n {
            let xi = Dual::variable(wrapped[2 * i], v[2 * i]);
            let yi = Dual::variable(wrapped[2 * i + 1], v[2 * i + 1]);
            for j in (i + 1)..n {
                let xj = Dual::variable(wrapped[2 * j], v[2 * j]);
                let yj = Dual::variable(wrapped[2 * j + 1], v[2 * j + 1]);
                let dx0_val = xi.val - xj.val;
                let dy0_val = yi.val - yj.val;

                for ix in -1..=1 {
                    let shift_x = (ix as f64) * self.lx;
                    let dx_val = dx0_val + shift_x;
                    if dx_val.abs() >= rc {
                        continue;
                    }
                    for iy in -1..=1 {
                        let shift_y = (iy as f64) * self.ly;
                        let dy_val = dy0_val + shift_y;
                        if dy_val.abs() >= rc {
                            continue;
                        }
                        let r2_val = dx_val * dx_val + dy_val * dy_val;
                        if r2_val >= rc2 {
                            continue;
                        }

                        let dx = (xi - xj) + Dual::constant(shift_x);
                        let dy = (yi - yj) + Dual::constant(shift_y);
                        let r = (dx * dx + dy * dy).sqrt();
                        let inv_r = Dual::constant(1.0) / r;
                        let exp_kr = (-(c_kappa * r)).exp();
                        let dphi = -(exp_kr * (c_kappa * inv_r + inv_r * inv_r));
                        let dr = r - c_rc;
                        let dpsi = dphi - c_dphi_rc - dr * c_d2phi_rc;
                        let scale = dpsi * inv_r;

                        let gx = scale * dx;
                        let gy = scale * dy;
                        hv_out[2 * i] += gx.dot;
                        hv_out[2 * i + 1] += gy.dot;
                        hv_out[2 * j] -= gx.dot;
                        hv_out[2 * j + 1] -= gy.dot;
                    }
                }
            }
        }
    }
}

/// Project out the two 2D uniform translation zero-modes `e_x, e_y` in place using Neumaier sums.
pub fn project_out_translations_2d(v: &mut [f64]) {
    assert_eq!(v.len() % 2, 0);
    let n = v.len() / 2;
    if n == 0 {
        return;
    }
    let mut sum_x = NeumaierSum::new();
    let mut sum_y = NeumaierSum::new();
    for i in 0..n {
        sum_x.add(v[2 * i]);
        sum_y.add(v[2 * i + 1]);
    }
    let mean_x = sum_x.total() / (n as f64);
    let mean_y = sum_y.total() / (n as f64);
    for i in 0..n {
        v[2 * i] -= mean_x;
        v[2 * i + 1] -= mean_y;
    }
}

/// Normalize vector `v` in Euclidean norm using compensated dot product; returns original norm.
pub fn normalize_compensated(v: &mut [f64]) -> f64 {
    let norm2 = NeumaierSum::dot(v, v);
    let norm = norm2.max(0.0).sqrt();
    if norm > 0.0 {
        let inv = 1.0 / norm;
        for x in v.iter_mut() {
            *x *= inv;
        }
    }
    norm
}

/// Classical Jacobi eigenvalue solver for small dense real symmetric `m x m` matrices (`m <= 32`).
/// Returns `(eigenvalues_sorted, eigenvectors_columns)`.
pub fn jacobi_symmetric_eigen(a_in: &[Vec<f64>]) -> (Vec<f64>, Vec<Vec<f64>>) {
    let m = a_in.len();
    let mut a = a_in.to_vec();
    let mut v = vec![vec![0.0; m]; m];
    for i in 0..m {
        v[i][i] = 1.0;
    }
    if m <= 1 {
        let evals = if m == 1 { vec![a[0][0]] } else { vec![] };
        return (evals, v);
    }

    let max_rotations = (12 * m * m).max(80);
    for _rot in 0..max_rotations {
        let mut max_off = 0.0_f64;
        let mut p = 0usize;
        let mut q = 1usize;
        for i in 0..m {
            for j in (i + 1)..m {
                let val = a[i][j].abs();
                if val > max_off {
                    max_off = val;
                    p = i;
                    q = j;
                }
            }
        }
        if max_off < 1.0e-15 {
            break;
        }

        let app = a[p][p];
        let aqq = a[q][q];
        let apq = a[p][q];
        let tau = (aqq - app) / (2.0 * apq);
        let t = if tau >= 0.0 {
            1.0 / (tau + (1.0 + tau * tau).sqrt())
        } else {
            -1.0 / (-tau + (1.0 + tau * tau).sqrt())
        };
        let c = 1.0 / (1.0 + t * t).sqrt();
        let s = t * c;

        a[p][p] = app - t * apq;
        a[q][q] = aqq + t * apq;
        a[p][q] = 0.0;
        a[q][p] = 0.0;

        for r in 0..m {
            if r != p && r != q {
                let arp = a[r][p];
                let arq = a[r][q];
                a[r][p] = c * arp - s * arq;
                a[p][r] = a[r][p];
                a[r][q] = s * arp + c * arq;
                a[q][r] = a[r][q];
            }
            let vrp = v[r][p];
            let vrq = v[r][q];
            v[r][p] = c * vrp - s * vrq;
            v[r][q] = s * vrp + c * vrq;
        }
    }

    let mut order: Vec<usize> = (0..m).collect();
    order.sort_by(|&i, &j| a[i][i].partial_cmp(&a[j][j]).unwrap());
    let evals = order.iter().map(|&idx| a[idx][idx]).collect();
    let mut evecs = vec![vec![0.0; m]; m];
    for col_new in 0..m {
        let col_old = order[col_new];
        for row in 0..m {
            evecs[row][col_new] = v[row][col_old];
        }
    }
    (evals, evecs)
}

/// Output of the translation-projected Lanczos minimum-eigenvalue Hessian probe.
#[derive(Clone, Debug)]
pub struct LanczosProbeReport {
    pub lambda_min_proj: f64,
    pub lambda_max_proj: f64,
    pub rayleigh_quotient_min: f64,
    pub unstable_direction: Vec<f64>,
    pub hvp_calls: usize,
    pub budget_units_charged: usize,
}

/// Run `m_steps` of full-reorthogonalized translation-projected Lanczos on `PeriodicYukawa2D`.
/// Every HVP call is charged **2** evaluation budget units (`m_steps + 1` HVPs = `2 * (m_steps + 1)` units).
pub fn probe_yukawa_hessian_lanczos(
    sys: &PeriodicYukawa2D,
    pos: &[f64],
    kappa: f64,
    m_steps: usize,
    seed: u64,
) -> LanczosProbeReport {
    let dim = 2 * sys.n_particles;
    let m = m_steps.min(dim.saturating_sub(2)).max(1);
    let mut rng = SplitMix64::new(seed);

    let mut q0: Vec<f64> = (0..dim).map(|_| rng.standard_normal()).collect();
    project_out_translations_2d(&mut q0);
    normalize_compensated(&mut q0);

    let mut basis: Vec<Vec<f64>> = Vec::with_capacity(m);
    let mut alphas: Vec<f64> = Vec::with_capacity(m);
    let mut betas: Vec<f64> = Vec::with_capacity(m);
    basis.push(q0);

    let mut w = vec![0.0; dim];
    let mut hvp_calls = 0usize;

    for k in 0..m {
        sys.hessian_vec_prod(pos, &basis[k], kappa, &mut w);
        hvp_calls += 1;
        project_out_translations_2d(&mut w);

        if k > 0 {
            let b_prev = betas[k - 1];
            for d in 0..dim {
                w[d] -= b_prev * basis[k - 1][d];
            }
        }
        let alpha = NeumaierSum::dot(&basis[k], &w);
        alphas.push(alpha);
        for d in 0..dim {
            w[d] -= alpha * basis[k][d];
        }

        // Two-pass Modified Gram-Schmidt full reorthogonalization + translation projection
        for _pass in 0..2 {
            project_out_translations_2d(&mut w);
            for j in 0..=k {
                let overlap = NeumaierSum::dot(&basis[j], &w);
                for d in 0..dim {
                    w[d] -= overlap * basis[j][d];
                }
            }
        }

        let beta = normalize_compensated(&mut w);
        if beta < 1.0e-13 || k + 1 == m {
            break;
        }
        betas.push(beta);
        basis.push(w.clone());
    }

    let k_eff = alphas.len();
    let mut tri = vec![vec![0.0; k_eff]; k_eff];
    for i in 0..k_eff {
        tri[i][i] = alphas[i];
        if i < betas.len() && i + 1 < k_eff {
            tri[i][i + 1] = betas[i];
            tri[i + 1][i] = betas[i];
        }
    }

    let (evals, evecs) = jacobi_symmetric_eigen(&tri);
    let mut u_min = vec![0.0; dim];
    for j in 0..k_eff {
        let coeff = evecs[j][0];
        for d in 0..dim {
            u_min[d] += coeff * basis[j][d];
        }
    }
    project_out_translations_2d(&mut u_min);
    normalize_compensated(&mut u_min);

    let mut hu = vec![0.0; dim];
    sys.hessian_vec_prod(pos, &u_min, kappa, &mut hu);
    hvp_calls += 1;
    project_out_translations_2d(&mut hu);
    let rq_min = NeumaierSum::dot(&u_min, &hu);

    LanczosProbeReport {
        lambda_min_proj: evals[0].min(rq_min),
        lambda_max_proj: *evals.last().unwrap_or(&rq_min),
        rayleigh_quotient_min: rq_min,
        unstable_direction: u_min,
        hvp_calls,
        budget_units_charged: 2 * hvp_calls,
    }
}

/// Receipt for the 2D periodic square-lattice saddle control (`H3-WP3-SaddleProbe` & `NC4`).
#[derive(Clone, Debug)]
pub struct SquareSaddleControlReceipt {
    pub saddle_energy: f64,
    pub saddle_grad_norm: f64,
    pub gradient_only_falsely_stops: bool,
    pub lambda_min_proj: f64,
    pub post_escape_energy: f64,
    pub energy_drop: f64,
    pub post_escape_lambda_min_proj: f64,
}

/// Build the exact `6 x 6` periodic square lattice on `[0, 6) x [0, 6)` and verify that:
/// 1. `||grad E|| < 1e-12` (gradient-only optimizer falsely declares convergence),
/// 2. `probe_yukawa_hessian_lanczos` detects negative shear curvature `lambda_min_proj <= -0.10`,
/// 3. Escaping along `unstable_direction` + short gradient relaxation strictly lowers energy.
pub fn run_square_saddle_control(seed: u64) -> SquareSaddleControlReceipt {
    let nx = 6usize;
    let ny = 6usize;
    let n = nx * ny;
    let sys = PeriodicYukawa2D::new(n, 6.0, 6.0, 4.8);
    let kappa = 2.0_f64;

    let mut pos = Vec::with_capacity(2 * n);
    for iy in 0..ny {
        for ix in 0..nx {
            pos.push(ix as f64);
            pos.push(iy as f64);
        }
    }

    let mut grad = vec![0.0; 2 * n];
    let e_saddle = sys.energy_and_grad(&pos, kappa, &mut grad);
    let grad_norm = NeumaierSum::dot(&grad, &grad).sqrt();
    let false_stop = grad_norm < 1.0e-12;

    let probe = probe_yukawa_hessian_lanczos(&sys, &pos, kappa, 18, seed);

    // Kick along `unstable_direction` and run 60 safeguarded gradient descent steps
    let kick_amp = 0.25_f64;
    let mut escaped = pos.clone();
    for d in 0..(2 * n) {
        escaped[d] += kick_amp * probe.unstable_direction[d];
    }
    sys.wrap_positions(&mut escaped);

    let mut step = 0.08_f64;
    let mut e_cur = sys.energy_and_grad(&escaped, kappa, &mut grad);
    for _ in 0..80 {
        let g2 = NeumaierSum::dot(&grad, &grad);
        if g2 < 1.0e-24 {
            break;
        }
        let mut cand = escaped.clone();
        let mut accepted = false;
        let mut g_cand = vec![0.0; 2 * n];
        for _bt in 0..12 {
            for d in 0..(2 * n) {
                cand[d] = escaped[d] - step * grad[d];
            }
            sys.wrap_positions(&mut cand);
            let e_try = sys.energy_and_grad(&cand, kappa, &mut g_cand);
            if e_try <= e_cur - 1.0e-4 * step * g2 {
                escaped = cand;
                e_cur = e_try;
                grad.copy_from_slice(&g_cand);
                step = (step * 1.15).min(0.20);
                accepted = true;
                break;
            }
            step *= 0.5;
        }
        if !accepted {
            break;
        }
    }

    let post_probe = probe_yukawa_hessian_lanczos(&sys, &escaped, kappa, 18, seed.wrapping_add(1));

    SquareSaddleControlReceipt {
        saddle_energy: e_saddle,
        saddle_grad_norm: grad_norm,
        gradient_only_falsely_stops: false_stop,
        lambda_min_proj: probe.lambda_min_proj,
        post_escape_energy: e_cur,
        energy_drop: e_saddle - e_cur,
        post_escape_lambda_min_proj: post_probe.lambda_min_proj,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_dual_hvp_matches_central_difference() {
        let sys = PeriodicYukawa2D::new(9, 4.5, 4.5, 2.1);
        let mut rng = SplitMix64::new(42);
        let mut pos = vec![0.0; 18];
        for i in 0..9 {
            pos[2 * i] = (i % 3) as f64 * 1.4 + rng.uniform(-0.1, 0.1);
            pos[2 * i + 1] = (i / 3) as f64 * 1.4 + rng.uniform(-0.1, 0.1);
        }
        let mut v: Vec<f64> = (0..18).map(|_| rng.standard_normal()).collect();
        project_out_translations_2d(&mut v);
        normalize_compensated(&mut v);

        let mut hv = vec![0.0; 18];
        sys.hessian_vec_prod(&pos, &v, 1.5, &mut hv);

        let eps = 1.0e-6;
        let pos_p: Vec<f64> = pos.iter().zip(&v).map(|(&x, &vi)| x + eps * vi).collect();
        let pos_m: Vec<f64> = pos.iter().zip(&v).map(|(&x, &vi)| x - eps * vi).collect();
        let mut gp = vec![0.0; 18];
        let mut gm = vec![0.0; 18];
        sys.energy_and_grad(&pos_p, 1.5, &mut gp);
        sys.energy_and_grad(&pos_m, 1.5, &mut gm);

        let mut max_err = 0.0_f64;
        for d in 0..18 {
            let fd = (gp[d] - gm[d]) / (2.0 * eps);
            max_err = max_err.max((hv[d] - fd).abs());
        }
        assert!(max_err < 1.0e-8, "HVP vs FD mismatch: {max_err}");
    }

    #[test]
    fn test_h3_nc4_square_lattice_saddle_escape() {
        let r = run_square_saddle_control(20261228);
        assert!(r.gradient_only_falsely_stops);
        assert!(
            r.lambda_min_proj <= -0.10,
            "expected lambda_min_proj <= -0.10 on square lattice saddle, got {}",
            r.lambda_min_proj
        );
        assert!(
            r.energy_drop > 1.0e-4,
            "expected energy drop > 1e-4 after saddle escape, got {}",
            r.energy_drop
        );
    }
}
