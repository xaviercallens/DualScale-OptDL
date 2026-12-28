#![forbid(unsafe_code)]
//! DualScale-OptDL — Work Package 3 (`DSDL-WP3-01`).
//!
//! Pure-Rust (`#![forbid(unsafe_code)]`, zero external crates) numerical kernels:
//! - [`compensated`]: Neumaier compensated accumulator and 106-bit `DdReal` (`two_sum` + IEEE-754 FMA `two_prod`).
//! - [`interval`]: Outward-rounded IEEE-754 interval arithmetic (`f64::next_down` / `f64::next_up`) certifying
//!   the 4-rotator frustrated XY pitchfork bifurcation (`w_c = 1/3`), 100/100 series-resistance trials, and the
//!   quartic symplectic floor (`S <= 8/3 - delta^4 / 6`).
//! - [`hessian_probe`]: Forward-mode dual-number directional HVP and translation-projected Lanczos minimum
//!   eigenvalue probe.
//! - [`ewald_homotopy`]: Strictly equalized 4-arm evaluation-budget (`900` units) 2D periodic Yukawa jamming
//!   benchmark on an `A_2`-commensurate torus.

pub mod compensated;
pub mod ewald_homotopy;
pub mod hessian_probe;
pub mod interval;

/// Deterministic SplitMix64 PRNG (Steele, Lea & Flood 2014) for reproducible cross-platform benchmarks.
#[derive(Clone, Debug)]
pub struct SplitMix64 {
    state: u64,
}

impl SplitMix64 {
    pub fn new(seed: u64) -> Self {
        Self { state: seed }
    }

    pub fn next_u64(&mut self) -> u64 {
        self.state = self.state.wrapping_add(0x9E37_79B9_7F4A_7C15);
        let mut z = self.state;
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
        z ^ (z >> 31)
    }

    /// Uniform random `f64` in `[0.0, 1.0)` using the top 53 bits.
    pub fn next_f64(&mut self) -> f64 {
        let bits = self.next_u64() >> 11;
        (bits as f64) * (1.0 / ((1u64 << 53) as f64))
    }

    /// Uniform random `f64` in `[lo, hi)`.
    pub fn uniform(&mut self, lo: f64, hi: f64) -> f64 {
        lo + (hi - lo) * self.next_f64()
    }

    /// Standard normal sample via Box-Muller transform.
    pub fn standard_normal(&mut self) -> f64 {
        let u1 = self.next_f64().max(1e-15);
        let u2 = self.next_f64();
        (-2.0 * u1.ln()).sqrt() * (2.0 * core::f64::consts::PI * u2).cos()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_splitmix64_determinism() {
        let mut r1 = SplitMix64::new(20261228);
        let mut r2 = SplitMix64::new(20261228);
        for _ in 0..32 {
            assert_eq!(r1.next_u64(), r2.next_u64());
        }
    }
}
