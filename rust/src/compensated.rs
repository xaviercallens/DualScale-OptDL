//! Neumaier compensated summation and 106-bit double-double (`DdReal`) arithmetic.
//!
//! Reference: Ogita, Rump & Oishi (2005), *Accurate Sum and Dot Product*, SIAM J. Sci. Comput. 26(6).

use core::ops::{Add, AddAssign, Mul, Neg, Sub};

/// Error-free transformation `s + e = a + b` (Knuth 1969).
#[inline]
pub fn two_sum(a: f64, b: f64) -> (f64, f64) {
    let s = a + b;
    let v = s - a;
    let e = (a - (s - v)) + (b - v);
    (s, e)
}

/// Fast error-free sum assuming `|a| >= |b|` (Dekker 1971).
#[inline]
pub fn quick_two_sum(a: f64, b: f64) -> (f64, f64) {
    let s = a + b;
    let e = b - (s - a);
    (s, e)
}

/// Error-free product `p + e = a * b` using IEEE-754 fused multiply-add.
#[inline]
pub fn two_prod(a: f64, b: f64) -> (f64, f64) {
    let p = a * b;
    let e = a.mul_add(b, -p);
    (p, e)
}

/// Neumaier (1974) compensated `f64` accumulator.
#[derive(Clone, Copy, Debug, Default)]
pub struct NeumaierSum {
    sum: f64,
    comp: f64,
}

impl NeumaierSum {
    #[inline]
    pub fn new() -> Self {
        Self { sum: 0.0, comp: 0.0 }
    }

    #[inline]
    pub fn add(&mut self, x: f64) {
        let t = self.sum + x;
        if self.sum.abs() >= x.abs() {
            self.comp += (self.sum - t) + x;
        } else {
            self.comp += (x - t) + self.sum;
        }
        self.sum = t;
    }

    #[inline]
    pub fn total(self) -> f64 {
        self.sum + self.comp
    }

    pub fn sum_slice(xs: &[f64]) -> f64 {
        let mut acc = Self::new();
        for &x in xs {
            acc.add(x);
        }
        acc.total()
    }

    pub fn dot(a: &[f64], b: &[f64]) -> f64 {
        assert_eq!(a.len(), b.len(), "dot product length mismatch");
        let mut acc = Self::new();
        for (&x, &y) in a.iter().zip(b.iter()) {
            let (p, e) = two_prod(x, y);
            acc.add(p);
            acc.add(e);
        }
        acc.total()
    }
}

/// Double-double real (`hi + lo`, ~106 bits of significand precision).
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct DdReal {
    pub hi: f64,
    pub lo: f64,
}

impl DdReal {
    pub const ZERO: Self = Self { hi: 0.0, lo: 0.0 };
    pub const ONE: Self = Self { hi: 1.0, lo: 0.0 };

    #[inline]
    pub fn from_f64(x: f64) -> Self {
        Self { hi: x, lo: 0.0 }
    }

    #[inline]
    pub fn to_f64(self) -> f64 {
        self.hi + self.lo
    }

    /// Accurate IEEE double-double addition without `|a| >= |b|` assumption (Priest / Hida-Li-Bailey).
    #[inline]
    pub fn accurate_add(self, rhs: Self) -> Self {
        let (s1, s2) = two_sum(self.hi, rhs.hi);
        let (t1, t2) = two_sum(self.lo, rhs.lo);
        let (c1, c2) = two_sum(s2, t1);
        let (v1, v2) = two_sum(s1, c1);
        let w = t2 + c2 + v2;
        let (hi, lo) = two_sum(v1, w);
        Self { hi, lo }
    }

    /// Double-double multiplication using hardware FMA `two_prod`.
    #[inline]
    pub fn accurate_mul(self, rhs: Self) -> Self {
        let (p1, p2) = two_prod(self.hi, rhs.hi);
        let p3 = p2 + (self.hi * rhs.lo + self.lo * rhs.hi) + self.lo * rhs.lo;
        let (hi, lo) = two_sum(p1, p3);
        Self { hi, lo }
    }

    /// Sum a slice of exact `f64` terms using Ogita-Rump-Oishi `Sum3` (~159-bit intermediate cascade)
    /// projected cleanly into 106-bit `DdReal`.
    pub fn sum_f64_slice(xs: &[f64]) -> Self {
        let mut p0 = 0.0_f64;
        let mut p1 = 0.0_f64;
        let mut p2 = 0.0_f64;
        for &x in xs {
            let (s0, e0) = two_sum(p0, x);
            p0 = s0;
            let (s1, e1) = two_sum(p1, e0);
            p1 = s1;
            p2 += e1;
        }
        Self::from_f64(p0)
            .accurate_add(Self::from_f64(p1))
            .accurate_add(Self::from_f64(p2))
    }

    /// Compensated dot product in ~106-bit `DdReal` precision using `two_prod`.
    pub fn dot_f64(a: &[f64], b: &[f64]) -> Self {
        assert_eq!(a.len(), b.len(), "dot_f64 length mismatch");
        let mut terms = Vec::with_capacity(2 * a.len());
        for (&x, &y) in a.iter().zip(b.iter()) {
            let (hi, lo) = two_prod(x, y);
            terms.push(hi);
            terms.push(lo);
        }
        Self::sum_f64_slice(&terms)
    }
}

impl Add for DdReal {
    type Output = Self;
    #[inline]
    fn add(self, rhs: Self) -> Self {
        self.accurate_add(rhs)
    }
}

impl AddAssign for DdReal {
    #[inline]
    fn add_assign(&mut self, rhs: Self) {
        *self = self.accurate_add(rhs);
    }
}

impl Neg for DdReal {
    type Output = Self;
    #[inline]
    fn neg(self) -> Self {
        Self {
            hi: -self.hi,
            lo: -self.lo,
        }
    }
}

impl Sub for DdReal {
    type Output = Self;
    #[inline]
    fn sub(self, rhs: Self) -> Self {
        self.accurate_add(-rhs)
    }
}

impl Mul for DdReal {
    type Output = Self;
    #[inline]
    fn mul(self, rhs: Self) -> Self {
        self.accurate_mul(rhs)
    }
}

/// Summary receipt for the ill-conditioned Ogita-Rump-Oishi cancellation benchmark (`H1-WP3-Compensated`).
#[derive(Clone, Debug)]
pub struct CancellationBenchmarkResult {
    pub num_terms: usize,
    pub sum_abs: f64,
    pub exact_sum_f64: f64,
    pub exact_sum_hi: f64,
    pub exact_sum_lo: f64,
    pub condition_number: f64,
    pub naive_f64_sum: f64,
    pub neumaier_sum: f64,
    pub ddreal_hi: f64,
    pub ddreal_lo: f64,
    pub naive_f64_rel_error: f64,
    pub neumaier_rel_error: f64,
    pub ddreal_rel_error: f64,
}

/// Construct a 1024-term ill-conditioned exact-`f64` Ogita-Rump-Oishi cancellation sequence
/// with condition number `> 1e19` (well above `1e16`), where every input term is an exact dyadic `f64`.
///
/// Exact analytical sum:
/// `S = sum_{k=1..=256} ( (2k + 1) * 2^-28 + (3k + 5) * 2^-40 )`
///   `= (256 * 257 + 256) * 2^-28 + (3 * 256 * 257 / 2 + 5 * 256) * 2^-40`
///   `= 66048 * 2^-28 + 99968 * 2^-40`
///   `= (66048 * 4096 + 99968) * 2^-40`
///   `= (270_532_608 + 99_968) * 2^-40 = 270_632_576 * 2^-40 = 2_114_317 * 2^-33`.
/// Note `2_114_317 < 2^22`, so this main part is an exact dyadic integer multiple of `2^-33`.
pub fn build_oro_cancellation_sequence() -> (Vec<f64>, DdReal) {
    let n_groups: usize = 256;
    let mut huge_pos = Vec::with_capacity(n_groups);
    let mut mid_small = Vec::with_capacity(2 * n_groups);
    let mut huge_neg = Vec::with_capacity(n_groups);

    let p52 = (1u64 << 52) as f64;
    let pm16 = f64::from_bits((1023u64 - 16) << 52); // 2^-16
    let pm4 = f64::from_bits((1023u64 - 4) << 52); // 2^-4
    let pm28 = f64::from_bits((1023u64 - 28) << 52); // 2^-28
    let pm40 = f64::from_bits((1023u64 - 40) << 52); // 2^-40

    for k in 1..=n_groups {
        let kf = k as f64;
        // a_k = 2^52 * (1 + k * 2^-16), uses <= 25 significand bits -> exact in f64
        let ak = p52 * (1.0 + kf * pm16);
        // b_k = k * 2^-4 + (2k + 1) * 2^-28, span 33 bits <= 53 -> exact in f64
        let bk = kf * pm4 + (2.0 * kf + 1.0) * pm28;
        // d_k = -k * 2^-4 + (3k + 5) * 2^-40, span 45 bits <= 53 -> exact in f64
        let dk = -kf * pm4 + (3.0 * kf + 5.0) * pm40;

        huge_pos.push(ak);
        mid_small.push(bk);
        mid_small.push(dk);
        huge_neg.push(-ak);
    }

    let mut seq = Vec::with_capacity(4 * n_groups);
    seq.extend_from_slice(&huge_pos);
    seq.extend_from_slice(&mid_small);
    seq.extend_from_slice(&huge_neg);

    let pm33 = f64::from_bits((1023u64 - 33) << 52);
    let exact_dyadic = (2_114_317.0_f64) * pm33;
    (seq, DdReal::from_f64(exact_dyadic))
}

/// Evaluate the 1025-term ill-conditioned cancellation benchmark including a `7 * 2^-82` low-order tail
/// so the true sum spans > 70 bits across `hi + lo`.
pub fn run_cancellation_benchmark() -> CancellationBenchmarkResult {
    let (mut seq, exact_part1) = build_oro_cancellation_sequence();
    let pm82 = f64::from_bits((1023u64 - 82) << 52);
    let tail = 7.0 * pm82;
    seq.push(tail);
    let exact = exact_part1 + DdReal::from_f64(tail);

    let mut naive = 0.0_f64;
    let mut sum_abs = 0.0_f64;
    for &x in &seq {
        naive += x;
        sum_abs += x.abs();
    }
    let neumaier = NeumaierSum::sum_slice(&seq);
    let dd = DdReal::sum_f64_slice(&seq);

    let exact_f64 = exact.to_f64();
    let cond = sum_abs / exact_f64.abs();
    let naive_err = ((naive - exact_f64) / exact_f64).abs();
    let neumaier_err = ((neumaier - exact_f64) / exact_f64).abs();
    let dd_diff = dd - exact;
    let dd_rel_err = (dd_diff.to_f64() / exact_f64).abs();

    CancellationBenchmarkResult {
        num_terms: seq.len(),
        sum_abs,
        exact_sum_f64: exact_f64,
        exact_sum_hi: exact.hi,
        exact_sum_lo: exact.lo,
        condition_number: cond,
        naive_f64_sum: naive,
        neumaier_sum: neumaier,
        ddreal_hi: dd.hi,
        ddreal_lo: dd.lo,
        naive_f64_rel_error: naive_err,
        neumaier_rel_error: neumaier_err,
        ddreal_rel_error: dd_rel_err,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_h1_oro_cancellation_sum() {
        let res = run_cancellation_benchmark();
        assert!(
            res.condition_number > 1.0e16,
            "condition number {} must exceed 1e16",
            res.condition_number
        );
        assert!(
            res.naive_f64_rel_error >= 1.0e-3,
            "naive f64 must lose digits on condition > 1e16, got {}",
            res.naive_f64_rel_error
        );
        assert!(
            res.ddreal_rel_error <= 1.0e-28,
            "DdReal relative error {} must be <= 1e-28",
            res.ddreal_rel_error
        );
    }

    #[test]
    fn test_neumaier_dot_orthogonality() {
        let a = [1.0e8, 1.0, -1.0e8, 2.0];
        let b = [1.0e8, 3.0, 1.0e8, -1.5];
        // Exact binary dot: 1e16 + 3.0 - 1e16 - 3.0 = 0.0
        let d_dd = DdReal::dot_f64(&a, &b);
        let d_neu = NeumaierSum::dot(&a, &b);
        assert_eq!(d_dd.to_f64(), 0.0);
        assert_eq!(d_neu, 0.0);
    }
}
