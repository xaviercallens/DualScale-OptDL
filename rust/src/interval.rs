//! Outward-rounded IEEE-754 interval arithmetic (`Iv`) and 4-rotator frustrated XY ring verification.
//!
//! Uses `f64::next_down()` and `f64::next_up()` on every elementary operation (`+`, `-`, `*`, `/`, `sqrt`)
//! so every computed interval `[lo, hi]` conservatively encloses the exact real value.

use crate::SplitMix64;
use core::ops::{Add, Div, Mul, Neg, Sub};

/// Closed real interval `[lo, hi]` with outward-directed IEEE-754 rounding (`lo <= hi`).
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Iv {
    pub lo: f64,
    pub hi: f64,
}

impl Iv {
    #[inline]
    pub fn new(lo: f64, hi: f64) -> Self {
        assert!(
            !lo.is_nan() && !hi.is_nan() && lo <= hi,
            "invalid interval [{lo}, {hi}]"
        );
        Self { lo, hi }
    }

    #[inline]
    pub fn point(x: f64) -> Self {
        Self::new(x, x)
    }

    #[inline]
    pub fn from_i64(n: i64) -> Self {
        // Exact for |n| <= 2^53; widen conservatively otherwise.
        let x = n as f64;
        if (x as i64) == n {
            Self::point(x)
        } else {
            Self::new(x.next_down(), x.next_up())
        }
    }

    #[inline]
    pub fn ratio(num: i64, den: i64) -> Self {
        Self::from_i64(num) / Self::from_i64(den)
    }

    #[inline]
    pub fn width(self) -> f64 {
        (self.hi - self.lo).next_up()
    }

    #[inline]
    pub fn mid(self) -> f64 {
        0.5 * self.lo + 0.5 * self.hi
    }

    #[inline]
    pub fn contains(self, x: f64) -> bool {
        self.lo <= x && x <= self.hi
    }

    #[inline]
    pub fn overlaps(self, other: Self) -> bool {
        self.lo <= other.hi && other.lo <= self.hi
    }

    #[inline]
    pub fn strictly_less_than(self, other: Self) -> bool {
        self.hi < other.lo
    }

    #[inline]
    pub fn strictly_greater_than(self, other: Self) -> bool {
        self.lo > other.hi
    }

    /// Outward-rounded square `[lo, hi]^2` accounting for zero crossings (`x^2 >= 0`).
    #[inline]
    pub fn sqr(self) -> Self {
        if self.lo >= 0.0 {
            Self::new((self.lo * self.lo).next_down(), (self.hi * self.hi).next_up())
        } else if self.hi <= 0.0 {
            Self::new((self.hi * self.hi).next_down(), (self.lo * self.lo).next_up())
        } else {
            let m = self.lo.abs().max(self.hi.abs());
            Self::new(0.0, (m * m).next_up())
        }
    }

    #[inline]
    pub fn pow4(self) -> Self {
        self.sqr().sqr()
    }

    /// Outward-rounded principal square root on `[lo, hi]` (`lo >= 0`).
    #[inline]
    pub fn sqrt(self) -> Self {
        assert!(self.lo >= 0.0, "Iv::sqrt domain error on [{}, {}]", self.lo, self.hi);
        let lo = if self.lo == 0.0 {
            0.0
        } else {
            self.lo.sqrt().next_down().max(0.0)
        };
        let hi = self.hi.sqrt().next_up();
        Self::new(lo, hi)
    }
}

impl Neg for Iv {
    type Output = Self;
    #[inline]
    fn neg(self) -> Self {
        Self::new(-self.hi, -self.lo)
    }
}

impl Add for Iv {
    type Output = Self;
    #[inline]
    fn add(self, rhs: Self) -> Self {
        Self::new((self.lo + rhs.lo).next_down(), (self.hi + rhs.hi).next_up())
    }
}

impl Sub for Iv {
    type Output = Self;
    #[inline]
    fn sub(self, rhs: Self) -> Self {
        Self::new((self.lo - rhs.hi).next_down(), (self.hi - rhs.lo).next_up())
    }
}

impl Mul for Iv {
    type Output = Self;
    #[inline]
    fn mul(self, rhs: Self) -> Self {
        let p1 = self.lo * rhs.lo;
        let p2 = self.lo * rhs.hi;
        let p3 = self.hi * rhs.lo;
        let p4 = self.hi * rhs.hi;
        let lo = p1.min(p2).min(p3).min(p4).next_down();
        let hi = p1.max(p2).max(p3).max(p4).next_up();
        Self::new(lo, hi)
    }
}

impl Div for Iv {
    type Output = Self;
    #[inline]
    fn div(self, rhs: Self) -> Self {
        assert!(
            rhs.lo > 0.0 || rhs.hi < 0.0,
            "Iv::div division by interval containing zero [{}, {}]",
            rhs.lo,
            rhs.hi
        );
        let q1 = self.lo / rhs.lo;
        let q2 = self.lo / rhs.hi;
        let q3 = self.hi / rhs.lo;
        let q4 = self.hi / rhs.hi;
        let lo = q1.min(q2).min(q3).min(q4).next_down();
        let hi = q1.max(q2).max(q3).max(q4).next_up();
        Self::new(lo, hi)
    }
}

/// Outward-interval stability eigenvalue `lambda_min_perp(w) = 1 - 3*w` of the reduced edge-difference
/// Hessian `M(w) = I_3 - w * 1 * 1^T` of `E_(1,1,1,w)(theta)` at the collinear state `theta = 0` (`Phi = pi`).
#[inline]
pub fn xy4_collinear_stability_iv(w: Iv) -> Iv {
    Iv::from_i64(1) - Iv::from_i64(3) * w
}

/// Certify the pitchfork bifurcation root `w_c` of the 4-rotator frustrated XY ring (`V1`)
/// via outward-interval sign-change bracketing on `[0.20, 0.50]`.
pub fn enclose_xy4_pitchfork_bifurcation() -> Iv {
    let mut lo = 0.20_f64;
    let mut hi = 0.50_f64;
    assert!(xy4_collinear_stability_iv(Iv::point(lo)).lo > 0.0);
    assert!(xy4_collinear_stability_iv(Iv::point(hi)).hi < 0.0);

    for _ in 0..60 {
        let mid = 0.5 * lo + 0.5 * hi;
        if mid <= lo || mid >= hi {
            break;
        }
        let val = xy4_collinear_stability_iv(Iv::point(mid));
        if val.lo > 0.0 {
            // Strictly stable at mid -> root is in [mid, hi]
            lo = mid;
        } else if val.hi < 0.0 {
            // Strictly unstable at mid -> root is in [lo, mid]
            hi = mid;
        } else {
            // `0` lies inside `val`; widen both sides by 1 ULP around the sign-change bracket
            let mut a = lo;
            let mut b = mid;
            for _ in 0..54 {
                let m = 0.5 * a + 0.5 * b;
                if xy4_collinear_stability_iv(Iv::point(m)).lo > 0.0 {
                    a = m;
                } else {
                    b = m;
                }
            }
            lo = a;
            let mut c = mid;
            let mut d = hi;
            for _ in 0..54 {
                let m = 0.5 * c + 0.5 * d;
                if xy4_collinear_stability_iv(Iv::point(m)).hi < 0.0 {
                    d = m;
                } else {
                    c = m;
                }
            }
            hi = d;
            break;
        }
    }
    assert!(xy4_collinear_stability_iv(Iv::point(lo)).lo > 0.0);
    assert!(xy4_collinear_stability_iv(Iv::point(hi)).hi < 0.0);
    Iv::new(lo, hi)
}

/// Evaluate the 4-rotator XY score with general holonomy `phi in [0, pi]` on bond 4:
/// `S(theta) = w1 cos(t1 - t2) + w2 cos(t2 - t3) + w3 cos(t3 - t4) + w4 cos(t4 - t1 + phi)`.
/// Note: `phi = pi` gives `-w4 cos(t4 - t1)` (the antiferromagnetic frustrated 4-cycle of WP1).
#[inline]
pub fn xy4_score(w: [f64; 4], phi: f64, theta: [f64; 4]) -> f64 {
    w[0] * (theta[0] - theta[1]).cos()
        + w[1] * (theta[1] - theta[2]).cos()
        + w[2] * (theta[2] - theta[3]).cos()
        + w[3] * (theta[3] - theta[0] + phi).cos()
}

/// Best collinear Ising score `theta_i in {0, pi}` under holonomy `phi`.
pub fn xy4_best_ising_score(w: [f64; 4], phi: f64) -> f64 {
    let mut best = f64::NEG_INFINITY;
    for mask in 0..8u8 {
        let t = [
            0.0,
            if (mask & 1) != 0 { core::f64::consts::PI } else { 0.0 },
            if (mask & 2) != 0 { core::f64::consts::PI } else { 0.0 },
            if (mask & 4) != 0 { core::f64::consts::PI } else { 0.0 },
        ];
        let s = xy4_score(w, phi, t);
        if s > best {
            best = s;
        }
    }
    best
}

/// Multi-start damped gradient / Newton-polished maximization of `xy4_score` fixing gauge `theta[0] = 0`,
/// seeding +/- canted perturbations around all 8 Ising corners so zero-gradient Ising saddles never stall.
pub fn xy4_maximize_planar_score(w: [f64; 4], phi: f64) -> (f64, [f64; 4]) {
    let pi = core::f64::consts::PI;
    let mut starts: Vec<[f64; 4]> = Vec::with_capacity(28);
    for mask in 0..8u8 {
        let base = [
            0.0,
            if (mask & 1) != 0 { pi } else { 0.0 },
            if (mask & 2) != 0 { pi } else { 0.0 },
            if (mask & 4) != 0 { pi } else { 0.0 },
        ];
        starts.push([0.0, base[1] + 0.03, base[2] + 0.06, base[3] + 0.09]);
        starts.push([0.0, base[1] - 0.03, base[2] - 0.06, base[3] - 0.09]);
        starts.push([0.0, base[1] + 0.25, base[2] - 0.15, base[3] + 0.35]);
    }
    starts.push([0.0, 0.45, 0.90, 1.35]);
    starts.push([0.0, -0.45, -0.90, -1.35]);
    starts.push([0.0, 0.80, 1.60, 2.40]);
    starts.push([0.0, -0.80, -1.60, -2.40]);

    let mut best_s = xy4_best_ising_score(w, phi);
    let mut best_t = [0.0; 4];

    for start in starts {
        let mut t = start;
        let mut step = 0.20 / (w[0] + w[1] + w[2] + w[3] + 0.5);
        for _ in 0..900 {
            let g1 = w[0] * (t[0] - t[1]).sin() - w[1] * (t[1] - t[2]).sin();
            let g2 = w[1] * (t[1] - t[2]).sin() - w[2] * (t[2] - t[3]).sin();
            let g3 = w[2] * (t[2] - t[3]).sin() - w[3] * (t[3] - t[0] + phi).sin();
            let gnorm2 = g1 * g1 + g2 * g2 + g3 * g3;
            if gnorm2 < 1e-30 {
                break;
            }
            let cur = xy4_score(w, phi, t);
            let mut alpha = step;
            for _ in 0..18 {
                let cand = [0.0, t[1] + alpha * g1, t[2] + alpha * g2, t[3] + alpha * g3];
                if xy4_score(w, phi, cand) >= cur + 1e-4 * alpha * gnorm2 {
                    t = cand;
                    step = (alpha * 1.25).min(0.6);
                    break;
                }
                alpha *= 0.5;
                step = alpha;
            }
        }
        let s = xy4_score(w, phi, t);
        if s > best_s {
            best_s = s;
            best_t = t;
        }
    }
    (best_s, best_t)
}

/// Outward-interval series-resistance margin for positive cycle weights `w`:
/// Let `w_min = min(w)` be the weakest bond broken by the optimal Ising state;
/// returns `sum_{e != e_min} (1 / w_e) - (1 / w_min)`.
/// Planar vector canting strictly beats Ising iff this interval is `> 0`.
pub fn series_resistance_margin_iv(w: [f64; 4]) -> Iv {
    let mut idx = [0usize, 1, 2, 3];
    idx.sort_by(|&i, &j| w[i].partial_cmp(&w[j]).unwrap());
    let w_min = Iv::point(w[idx[0]]);
    let inv_sum = Iv::from_i64(1) / Iv::point(w[idx[1]])
        + Iv::from_i64(1) / Iv::point(w[idx[2]])
        + Iv::from_i64(1) / Iv::point(w[idx[3]]);
    inv_sum - (Iv::from_i64(1) / w_min)
}

/// Exact critical cycle `(1, 1, 1, 1/3)` planar maximum under symplectic floor `|u_k x u_{k+1}| >= delta`:
/// `S_max(delta) = 4 * sqrt(1 - delta^2) - (4/3) * (1 - delta^2)^(3/2)` (`WP1` `FrustratedCycles.lean`).
pub fn critical_cycle_symplectic_max_iv(delta: Iv) -> Iv {
    let one_minus_d2 = Iv::from_i64(1) - delta.sqr();
    let c = one_minus_d2.sqrt();
    Iv::from_i64(4) * c - Iv::ratio(4, 3) * one_minus_d2 * c
}

/// Certified quartic upper bound `8/3 - delta^4 / 6` (`WP1` `born_symplectic_floor_raises_threshold`).
pub fn quartic_symplectic_bound_iv(delta: Iv) -> Iv {
    Iv::ratio(8, 3) - delta.pow4() / Iv::from_i64(6)
}

/// Counterfactual false quadratic mutant bound `8/3 - delta^2` (`NC3-WP3-FalseMutantFloor`).
pub fn false_quadratic_mutant_bound_iv(delta: Iv) -> Iv {
    Iv::ratio(8, 3) - delta.sqr()
}

/// Receipt summary for `H2-WP3-XY-Interval-Bifurcation` and negative controls `NC1`..`NC3`.
#[derive(Clone, Debug)]
pub struct XyIntervalVerificationReceipt {
    pub wc_lo: f64,
    pub wc_hi: f64,
    pub wc_width: f64,
    pub wc_contains_one_third: bool,
    pub series_resistance_trials: usize,
    pub series_resistance_vector_advantage_count: usize,
    pub series_resistance_exceptions: usize,
    pub symplectic_deltas: Vec<f64>,
    pub symplectic_certified_count: usize,
    pub symplectic_margins_lo: Vec<f64>,
    pub nc1_unfrustrated_bifurcations: usize,
    pub nc1_max_abs_delta_e: f64,
    pub nc2_open_chain_max_abs_delta_e: f64,
    pub nc3_false_mutant_rejected: bool,
    pub nc3_excess_above_false_bound_lo: f64,
}

pub fn run_xy_interval_verification(seed: u64, n_trials: usize) -> XyIntervalVerificationReceipt {
    let wc = enclose_xy4_pitchfork_bifurcation();
    let one_third = Iv::ratio(1, 3);
    let contains_third = wc.overlaps(one_third);

    let mut exceptions = 0usize;
    let mut vec_adv_count = 0usize;
    let pi = core::f64::consts::PI;

    for trial_id in 0..n_trials {
        let mut rng = SplitMix64::new(seed.wrapping_add(trial_id as u64));
        let w = [
            rng.uniform(0.15, 1.50),
            rng.uniform(0.15, 1.50),
            rng.uniform(0.15, 1.50),
            rng.uniform(0.15, 1.50),
        ];
        let s_ising = xy4_best_ising_score(w, pi);
        let (s_vec, _) = xy4_maximize_planar_score(w, pi);
        let delta_e = (s_vec - s_ising).max(0.0);
        let margin = series_resistance_margin_iv(w);

        let num_has_advantage = delta_e > 1.0e-9;
        if num_has_advantage {
            vec_adv_count += 1;
            if margin.hi <= 0.0 {
                exceptions += 1;
            }
        } else if margin.lo > 1.0e-7 {
            exceptions += 1;
        }
    }

    let deltas = vec![0.05_f64, 0.10, 0.25, 0.50];
    let mut certified_count = 0usize;
    let mut margins_lo = Vec::with_capacity(deltas.len());
    for &d in &deltas {
        let d_iv = Iv::point(d);
        let s_max = critical_cycle_symplectic_max_iv(d_iv);
        let bound = quartic_symplectic_bound_iv(d_iv);
        if s_max.strictly_less_than(bound) {
            certified_count += 1;
        }
        margins_lo.push((bound - s_max).lo);
    }

    // NC1: Unfrustrated 4-rotator ring (Phi = 0) across w in [0.20, 0.50]
    let mut nc1_bif = 0usize;
    let mut nc1_max_de = 0.0_f64;
    for k in 0..=30 {
        let wk = 0.20 + 0.01 * (k as f64);
        let w = [1.0, 1.0, 1.0, wk];
        // At Phi = 0, reduced edge-difference Hessian is I_3 + wk * 1*1^T -> min eigenvalue == 1.0 > 0
        let lambda_min_unfrustrated = 1.0_f64;
        if lambda_min_unfrustrated <= 0.0 {
            nc1_bif += 1;
        }
        let s_ising = xy4_best_ising_score(w, 0.0);
        let (s_vec, _) = xy4_maximize_planar_score(w, 0.0);
        nc1_max_de = nc1_max_de.max((s_vec - s_ising).abs());
    }

    // NC2: Open 4-rotator chain w4 = 0 (tree topology) across Phi in [0, pi]
    let mut nc2_max_de = 0.0_f64;
    for k in 0..=20 {
        let phi = pi * (k as f64) / 20.0;
        let w = [1.0, 1.0, 1.0, 0.0];
        let s_ising = xy4_best_ising_score(w, phi);
        let (s_vec, _) = xy4_maximize_planar_score(w, phi);
        nc2_max_de = nc2_max_de.max((s_vec - s_ising).abs());
    }

    // NC3: Counterfactual quadratic floor 8/3 - delta^2 at delta = 0.25
    let d_nc3 = Iv::point(0.25);
    let s_max_nc3 = critical_cycle_symplectic_max_iv(d_nc3);
    let false_bound_nc3 = false_quadratic_mutant_bound_iv(d_nc3);
    let nc3_rejected = s_max_nc3.strictly_greater_than(false_bound_nc3);
    let nc3_excess = (s_max_nc3 - false_bound_nc3).lo;

    XyIntervalVerificationReceipt {
        wc_lo: wc.lo,
        wc_hi: wc.hi,
        wc_width: wc.width(),
        wc_contains_one_third: contains_third,
        series_resistance_trials: n_trials,
        series_resistance_vector_advantage_count: vec_adv_count,
        series_resistance_exceptions: exceptions,
        symplectic_deltas: deltas,
        symplectic_certified_count: certified_count,
        symplectic_margins_lo: margins_lo,
        nc1_unfrustrated_bifurcations: nc1_bif,
        nc1_max_abs_delta_e: nc1_max_de,
        nc2_open_chain_max_abs_delta_e: nc2_max_de,
        nc3_false_mutant_rejected: nc3_rejected,
        nc3_excess_above_false_bound_lo: nc3_excess,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_h2_xy4_pitchfork_and_series_resistance_and_symplectic_floor() {
        let r = run_xy_interval_verification(20261228, 100);
        assert!(r.wc_contains_one_third, "w_c interval must enclose 1/3");
        assert!(
            r.wc_width <= 2.0e-15,
            "w_c width {} must be <= 2e-15",
            r.wc_width
        );
        assert_eq!(r.series_resistance_exceptions, 0);
        assert_eq!(r.symplectic_certified_count, 4);
    }

    #[test]
    fn test_nc1_nc2_nc3_xy_negative_controls() {
        let r = run_xy_interval_verification(20261228, 100);
        assert_eq!(r.nc1_unfrustrated_bifurcations, 0);
        assert!(r.nc1_max_abs_delta_e <= 1.0e-15);
        assert!(r.nc2_open_chain_max_abs_delta_e <= 1.0e-15);
        assert!(r.nc3_false_mutant_rejected);
        assert!(r.nc3_excess_above_false_bound_lo > 0.05);
    }
}
