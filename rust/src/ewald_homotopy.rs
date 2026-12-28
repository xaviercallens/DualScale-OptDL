//! 4-arm matched-budget (`900` evaluation units) 2D periodic Yukawa jamming benchmark (`H4-WP3-YukawaHomotopy`).
//!
//! System: `N = 36` repulsive Yukawa particles on the `6 x 6` `A_2`-commensurate periodic torus
//! `L_x = 6.0`, `L_y = 3 * sqrt(3) ~= 5.196152422706632`, target screening `kappa_target = 2.0`,
//! `C^2`-smooth cutoff `R_c = 4.8 < L_y`.
//!
//! Budget accounting (strictly enforced across all 4 arms):
//! - 1 `energy_and_grad` call = **1** evaluation unit.
//! - 1 `hessian_vec_prod` call = **2** evaluation units.
//! Total budget per seed and per arm = `900` evaluation units.

use crate::compensated::NeumaierSum;
use crate::hessian_probe::{probe_yukawa_hessian_lanczos, PeriodicYukawa2D};
use crate::SplitMix64;

pub const N_PARTICLES: usize = 36;
pub const TORUS_LX: f64 = 6.0;
pub const TORUS_CUTOFF_RC: f64 = 4.8;
pub const TARGET_KAPPA: f64 = 2.0;

#[inline]
pub fn torus_ly() -> f64 {
    3.0 * 3.0_f64.sqrt()
}

pub fn build_a2_torus_system() -> PeriodicYukawa2D {
    PeriodicYukawa2D::new(N_PARTICLES, TORUS_LX, torus_ly(), TORUS_CUTOFF_RC)
}

/// Ideal `6 x 6` triangular `A_2` crystal positions on `[0, 6) x [0, 3*sqrt(3))` (`a = 1.0`).
/// Cited strictly as `Tier A-cond` (conditional on Montgomery 1988 / unreviewed upstream Lean proof).
pub fn build_ideal_a2_lattice() -> Vec<f64> {
    let mut pos = Vec::with_capacity(2 * N_PARTICLES);
    let dy = 0.5 * 3.0_f64.sqrt();
    for q in 0..6usize {
        let shift = if (q & 1) == 1 { 0.5 } else { 0.0 };
        for p in 0..6usize {
            pos.push((p as f64) + shift);
            pos.push((q as f64) * dy);
        }
    }
    pos
}

/// Generate paired high-frustration initial configuration `seed_idx`:
/// Clustered sub-box square-registry packing compressed into `[0, 0.56 * L_x) x [0, 0.82 * L_y)`
/// plus uniform SplitMix64 jitter, creating both macroscopic density void frustration (IR) and
/// 4-fold / 5-7 disclination barriers (UV).
pub fn generate_frustrated_initial_state(base_seed: u64, seed_idx: usize) -> Vec<f64> {
    let mut rng = SplitMix64::new(base_seed.wrapping_add(10_000 + (seed_idx as u64) * 97));
    let lx = TORUS_LX;
    let ly = torus_ly();
    let mut pos = Vec::with_capacity(2 * N_PARTICLES);

    // Two dense compressed sub-clusters separated by depleted channels + square-like local registry
    for row in 0..6usize {
        for col in 0..6usize {
            let cluster_x = if col < 3 {
                0.22 * (col as f64) * (lx / 3.0) + 0.35
            } else {
                0.52 * lx + 0.22 * ((col - 3) as f64) * (lx / 3.0)
            };
            let stag = if ((row + seed_idx) % 3) == 0 { 0.14 } else { 0.0 };
            let base_y = 0.12 * ly + 0.76 * ly * ((row as f64) / 5.5);
            let x = (cluster_x + stag + rng.uniform(-0.16, 0.16)).rem_euclid(lx);
            let y = (base_y + rng.uniform(-0.16, 0.16)).rem_euclid(ly);
            pos.push(x);
            pos.push(y);
        }
    }
    pos
}

/// Count particles whose first-shell coordination number (`0 < r < 1.32`) differs from `6` (the `A_2` crystal value).
pub fn count_hexagonal_coordination_defects(sys: &PeriodicYukawa2D, pos: &[f64]) -> usize {
    let n = sys.n_particles;
    let mut wrapped = pos.to_vec();
    sys.wrap_positions(&mut wrapped);
    let r_shell2 = 1.32_f64 * 1.32_f64;

    let mut deg = vec![0usize; n];
    for i in 0..n {
        for j in (i + 1)..n {
            let mut dx = wrapped[2 * i] - wrapped[2 * j];
            let mut dy = wrapped[2 * i + 1] - wrapped[2 * j + 1];
            dx -= sys.lx * (dx / sys.lx).round();
            dy -= sys.ly * (dy / sys.ly).round();
            let r2 = dx * dx + dy * dy;
            if r2 < r_shell2 {
                deg[i] += 1;
                deg[j] += 1;
            }
        }
    }
    deg.into_iter().filter(|&z| z != 6).count()
}

/// Safeguarded Barzilai-Borwein / clipped steepest-descent relaxation at fixed `kappa`
/// consuming **at most** `max_evals` force evaluations (`1` unit each).
/// Returns `(final_energy, grad_norm, evals_used)`.
pub fn relax_fixed_kappa_budgeted(
    sys: &PeriodicYukawa2D,
    pos: &mut [f64],
    kappa: f64,
    max_evals: usize,
    thermal_noise_init: f64,
    rng: &mut Option<SplitMix64>,
) -> (f64, f64, usize) {
    let dim = pos.len();
    sys.wrap_positions(pos);
    if max_evals == 0 {
        return (0.0, 0.0, 0);
    }

    let mut grad = vec![0.0; dim];
    let mut e_cur = sys.energy_and_grad(pos, kappa, &mut grad);
    let mut used = 1usize;

    let mut prev_pos = pos.to_vec();
    let mut prev_grad = grad.clone();
    let mut alpha = 0.04_f64;
    let max_disp = 0.10_f64;

    while used < max_evals {
        let gnorm = NeumaierSum::dot(&grad, &grad).sqrt();
        if gnorm < 1.0e-12 && thermal_noise_init == 0.0 {
            // Burn no synthetic loops if converged? Wait: to keep evaluation-budget semantics transparent,
            // we simply return actual `used <= max_evals`; we never fabricate work and never exceed `max_evals`.
            return (e_cur, gnorm, used);
        }

        // Compute clipped step direction
        let mut step_scale = alpha;
        let mut max_comp = 0.0_f64;
        for &g in &grad {
            max_comp = max_comp.max((step_scale * g).abs());
        }
        if max_comp > max_disp {
            step_scale *= max_disp / max_comp;
        }

        let progress = (used as f64) / (max_evals as f64);
        let noise_amp = if progress < 0.55 {
            thermal_noise_init * (1.0 - progress / 0.55)
        } else {
            0.0
        };

        for d in 0..dim {
            prev_pos[d] = pos[d];
            prev_grad[d] = grad[d];
            let thermal = if noise_amp > 0.0 {
                if let Some(r) = rng.as_mut() {
                    noise_amp * r.standard_normal()
                } else {
                    0.0
                }
            } else {
                0.0
            };
            pos[d] -= step_scale * grad[d] + thermal;
        }

        e_cur = sys.energy_and_grad(pos, kappa, &mut grad);
        used += 1;

        // Barzilai-Borwein step size update with safety clamps
        let mut s_dot_y = NeumaierSum::new();
        let mut y_dot_y = NeumaierSum::new();
        for d in 0..dim {
            let sd = pos[d] - prev_pos[d];
            let yd = grad[d] - prev_grad[d];
            s_dot_y.add(sd * yd);
            y_dot_y.add(yd * yd);
        }
        let sy = s_dot_y.total();
        let yy = y_dot_y.total();
        if sy > 1.0e-16 && yy > 1.0e-16 {
            alpha = (sy / yy).clamp(1.0e-4, 0.18);
        } else {
            alpha = (alpha * 0.7).clamp(1.0e-4, 0.08);
        }
    }

    sys.wrap_positions(pos);
    let gnorm = NeumaierSum::dot(&grad, &grad).sqrt();
    (e_cur, gnorm, used)
}

#[derive(Clone, Debug)]
pub struct SingleSeedArmOutcome {
    pub seed_idx: usize,
    pub arm_name: &'static str,
    pub final_energy: f64,
    pub excess_energy_over_a2: f64,
    pub grad_norm: f64,
    pub defect_particles: usize,
    pub trapped_defective: bool,
    pub budget_units_used: usize,
    pub final_positions: Vec<f64>,
}

/// Run all 4 matched-budget arms (`budget_units = 900`) on seed `seed_idx`.
pub fn run_four_arms_on_seed(
    sys: &PeriodicYukawa2D,
    e_a2: f64,
    base_seed: u64,
    seed_idx: usize,
    budget_units: usize,
) -> [SingleSeedArmOutcome; 4] {
    let init = generate_frustrated_initial_state(base_seed, seed_idx);

    // Arm-A: Direct Quench at fixed kappa = 2.0 (900 units)
    let mut pos_a = init.clone();
    let (e_a, g_a, u_a) =
        relax_fixed_kappa_budgeted(sys, &mut pos_a, TARGET_KAPPA, budget_units, 0.0, &mut None);
    let def_a = count_hexagonal_coordination_defects(sys, &pos_a);

    // Arm-B: Thermal Perturbed Anneal at fixed kappa = 2.0 (900 units)
    let mut pos_b = init.clone();
    let mut rng_b = Some(SplitMix64::new(base_seed.wrapping_add(20_000 + seed_idx as u64)));
    let (e_b, g_b, u_b) =
        relax_fixed_kappa_budgeted(sys, &mut pos_b, TARGET_KAPPA, budget_units, 0.045, &mut rng_b);
    let def_b = count_hexagonal_coordination_defects(sys, &pos_b);

    // Arm-C: Open Dual-Scale Ewald Homotopy kappa: 0.35 -> 2.0 in 6 stages (6 * 150 = 900 units)
    let stages_c = [0.35_f64, 0.55, 0.80, 1.15, 1.55, TARGET_KAPPA];
    let per_stage_c = budget_units / stages_c.len();
    let mut pos_c = init.clone();
    let mut used_c = 0usize;
    let mut e_c = 0.0;
    let mut g_c = 0.0;
    for (idx, &kap) in stages_c.iter().enumerate() {
        let alloc = if idx + 1 == stages_c.len() {
            budget_units - used_c
        } else {
            per_stage_c
        };
        let (ec, gc, uc) = relax_fixed_kappa_budgeted(sys, &mut pos_c, kap, alloc, 0.0, &mut None);
        e_c = ec;
        g_c = gc;
        used_c += uc;
    }
    let def_c = count_hexagonal_coordination_defects(sys, &pos_c);

    // Arm-D: Closed Dual-Scale Ewald Homotopy + Translation-Projected Lanczos Saddle/Soft-Mode Escape
    // Strictly capped at `budget_units` (charges 2 units per HVP!).
    let probe_m = 10usize; // <= 11 HVPs -> 22 units + 2 trial energy evals = 24 units reserved
    let reserved_for_probe_and_polish = 180usize;
    let homotopy_budget_d = budget_units.saturating_sub(reserved_for_probe_and_polish);
    let per_stage_d = homotopy_budget_d / stages_c.len();

    let mut pos_d = init;
    let mut used_d = 0usize;
    for (idx, &kap) in stages_c.iter().enumerate() {
        let alloc = if idx + 1 == stages_c.len() {
            homotopy_budget_d - used_d
        } else {
            per_stage_d
        };
        let (_, _, ud) = relax_fixed_kappa_budgeted(sys, &mut pos_d, kap, alloc, 0.0, &mut None);
        used_d += ud;
    }

    // Lanczos Hessian probe at target kappa = 2.0 (every HVP charged 2 units!)
    let probe = probe_yukawa_hessian_lanczos(
        sys,
        &pos_d,
        TARGET_KAPPA,
        probe_m,
        base_seed.wrapping_add(30_000 + seed_idx as u64),
    );
    used_d += probe.budget_units_charged;

    // If negative curvature OR defective non-hexagonal trapping remains, test +/- softest mode escape
    let def_mid = count_hexagonal_coordination_defects(sys, &pos_d);
    if (probe.lambda_min_proj < 0.05 || def_mid > 0) && used_d + 3 < budget_units {
        let mut g_tmp = vec![0.0; 2 * N_PARTICLES];
        let e_mid = sys.energy_and_grad(&pos_d, TARGET_KAPPA, &mut g_tmp);
        used_d += 1;

        let kick = 0.22_f64;
        let mut cand_plus = pos_d.clone();
        let mut cand_minus = pos_d.clone();
        for d in 0..(2 * N_PARTICLES) {
            cand_plus[d] += kick * probe.unstable_direction[d];
            cand_minus[d] -= kick * probe.unstable_direction[d];
        }
        sys.wrap_positions(&mut cand_plus);
        sys.wrap_positions(&mut cand_minus);
        let e_plus = sys.energy_and_grad(&cand_plus, TARGET_KAPPA, &mut g_tmp);
        let e_minus = sys.energy_and_grad(&cand_minus, TARGET_KAPPA, &mut g_tmp);
        used_d += 2;

        if probe.lambda_min_proj < 0.0 {
            pos_d = if e_plus <= e_minus { cand_plus } else { cand_minus };
        } else if def_mid > 0 {
            // Soft-mode basin hop only if we keep best after final polish; compare polished hop vs unhopped?
            // Split remaining polish budget cleanly or hop along lower-barrier direction!
            let remaining = budget_units.saturating_sub(used_d);
            let half = remaining / 2;
            let mut branch_keep = pos_d.clone();
            let (e_keep, g_keep, u_keep) =
                relax_fixed_kappa_budgeted(sys, &mut branch_keep, TARGET_KAPPA, half, 0.0, &mut None);
            used_d += u_keep;

            let mut branch_hop = if e_plus <= e_minus { cand_plus } else { cand_minus };
            let rest = budget_units.saturating_sub(used_d);
            let (e_hop, g_hop, u_hop) =
                relax_fixed_kappa_budgeted(sys, &mut branch_hop, TARGET_KAPPA, rest, 0.0, &mut None);
            used_d += u_hop;

            let (e_d, g_d, final_d) = if e_hop < e_keep - 1.0e-9 || (e_mid < e_keep) {
                if e_hop <= e_keep {
                    (e_hop, g_hop, branch_hop)
                } else {
                    (e_keep, g_keep, branch_keep)
                }
            } else {
                (e_keep, g_keep, branch_keep)
            };
            let def_d = count_hexagonal_coordination_defects(sys, &final_d);
            assert!(used_d <= budget_units, "Arm-D exceeded budget: {used_d} > {budget_units}");
            return [
                make_outcome(seed_idx, "Arm-A_DirectQuench", e_a, e_a2, g_a, def_a, u_a, pos_a),
                make_outcome(seed_idx, "Arm-B_ThermalAnneal", e_b, e_a2, g_b, def_b, u_b, pos_b),
                make_outcome(seed_idx, "Arm-C_OpenHomotopy", e_c, e_a2, g_c, def_c, used_c, pos_c),
                make_outcome(seed_idx, "Arm-D_ClosedHomotopyProbe", e_d, e_a2, g_d, def_d, used_d, final_d),
            ];
        }
    }

    let rem_d = budget_units.saturating_sub(used_d);
    let (e_d, g_d, u_rem) =
        relax_fixed_kappa_budgeted(sys, &mut pos_d, TARGET_KAPPA, rem_d, 0.0, &mut None);
    used_d += u_rem;
    assert!(used_d <= budget_units, "Arm-D exceeded budget: {used_d} > {budget_units}");
    let def_d = count_hexagonal_coordination_defects(sys, &pos_d);

    [
        make_outcome(seed_idx, "Arm-A_DirectQuench", e_a, e_a2, g_a, def_a, u_a, pos_a),
        make_outcome(seed_idx, "Arm-B_ThermalAnneal", e_b, e_a2, g_b, def_b, u_b, pos_b),
        make_outcome(seed_idx, "Arm-C_OpenHomotopy", e_c, e_a2, g_c, def_c, used_c, pos_c),
        make_outcome(seed_idx, "Arm-D_ClosedHomotopyProbe", e_d, e_a2, g_d, def_d, used_d, pos_d),
    ]
}

fn make_outcome(
    seed_idx: usize,
    arm_name: &'static str,
    final_energy: f64,
    e_a2: f64,
    grad_norm: f64,
    defect_particles: usize,
    budget_units_used: usize,
    final_positions: Vec<f64>,
) -> SingleSeedArmOutcome {
    let excess = final_energy - e_a2;
    let trapped = defect_particles > 0 || excess > 1.0e-3;
    SingleSeedArmOutcome {
        seed_idx,
        arm_name,
        final_energy,
        excess_energy_over_a2: excess,
        grad_norm,
        defect_particles,
        trapped_defective: trapped,
        budget_units_used,
        final_positions,
    }
}

#[derive(Clone, Debug)]
pub struct ArmAggregateSummary {
    pub arm_name: &'static str,
    pub mean_energy: f64,
    pub mean_excess_over_a2: f64,
    pub defect_trapping_count: usize,
    pub defect_trapping_rate: f64,
    pub mean_defect_particles: f64,
    pub max_budget_units_used: usize,
    pub min_excess_over_a2: f64,
}

#[derive(Clone, Debug)]
pub struct YukawaBenchmarkSuiteReceipt {
    pub n_seeds: usize,
    pub budget_units_cap: usize,
    pub a2_reference_energy: f64,
    pub a2_reference_grad_norm: f64,
    pub a2_reference_lambda_min_proj: f64,
    pub a2_floor_violations: usize,
    pub arm_summaries: [ArmAggregateSummary; 4],
    pub per_seed_outcomes: Vec<[SingleSeedArmOutcome; 4]>,
}

pub fn run_yukawa_jamming_benchmark(
    base_seed: u64,
    n_seeds: usize,
    budget_units: usize,
) -> YukawaBenchmarkSuiteReceipt {
    let sys = build_a2_torus_system();
    let a2_pos = build_ideal_a2_lattice();
    let mut g_a2 = vec![0.0; 2 * N_PARTICLES];
    let e_a2 = sys.energy_and_grad(&a2_pos, TARGET_KAPPA, &mut g_a2);
    let gnorm_a2 = NeumaierSum::dot(&g_a2, &g_a2).sqrt();
    let probe_a2 = probe_yukawa_hessian_lanczos(&sys, &a2_pos, TARGET_KAPPA, 16, base_seed);

    let mut per_seed = Vec::with_capacity(n_seeds);
    let mut floor_violations = 0usize;

    for s in 0..n_seeds {
        let row = run_four_arms_on_seed(&sys, e_a2, base_seed, s, budget_units);
        for outcome in &row {
            if outcome.final_energy < e_a2 - 1.0e-9 {
                floor_violations += 1;
            }
        }
        per_seed.push(row);
    }

    let names = [
        "Arm-A_DirectQuench",
        "Arm-B_ThermalAnneal",
        "Arm-C_OpenHomotopy",
        "Arm-D_ClosedHomotopyProbe",
    ];
    let summaries = core::array::from_fn(|arm_idx| {
        let mut sum_e = NeumaierSum::new();
        let mut sum_ex = NeumaierSum::new();
        let mut sum_def = 0usize;
        let mut trap_cnt = 0usize;
        let mut max_u = 0usize;
        let mut min_ex = f64::INFINITY;
        for row in &per_seed {
            let o = &row[arm_idx];
            sum_e.add(o.final_energy);
            sum_ex.add(o.excess_energy_over_a2);
            sum_def += o.defect_particles;
            if o.trapped_defective {
                trap_cnt += 1;
            }
            max_u = max_u.max(o.budget_units_used);
            min_ex = min_ex.min(o.excess_energy_over_a2);
        }
        let nf = n_seeds as f64;
        ArmAggregateSummary {
            arm_name: names[arm_idx],
            mean_energy: sum_e.total() / nf,
            mean_excess_over_a2: sum_ex.total() / nf,
            defect_trapping_count: trap_cnt,
            defect_trapping_rate: (trap_cnt as f64) / nf,
            mean_defect_particles: (sum_def as f64) / nf,
            max_budget_units_used: max_u,
            min_excess_over_a2: min_ex,
        }
    });

    YukawaBenchmarkSuiteReceipt {
        n_seeds,
        budget_units_cap: budget_units,
        a2_reference_energy: e_a2,
        a2_reference_grad_norm: gnorm_a2,
        a2_reference_lambda_min_proj: probe_a2.lambda_min_proj,
        a2_floor_violations: floor_violations,
        arm_summaries: summaries,
        per_seed_outcomes: per_seed,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_a2_crystal_is_stationary_and_locally_stable() {
        let sys = build_a2_torus_system();
        let pos = build_ideal_a2_lattice();
        let mut grad = vec![0.0; 2 * N_PARTICLES];
        let _e = sys.energy_and_grad(&pos, TARGET_KAPPA, &mut grad);
        let gnorm = NeumaierSum::dot(&grad, &grad).sqrt();
        assert!(gnorm < 1.0e-12, "ideal A2 grad norm {gnorm} must be < 1e-12");
        let probe = probe_yukawa_hessian_lanczos(&sys, &pos, TARGET_KAPPA, 16, 20261228);
        assert!(
            probe.lambda_min_proj > 1.0e-3,
            "ideal A2 must have positive projected stiffness, got {}",
            probe.lambda_min_proj
        );
        assert_eq!(count_hexagonal_coordination_defects(&sys, &pos), 0);
    }

    #[test]
    fn test_budget_never_exceeded_across_four_arms() {
        let res = run_yukawa_jamming_benchmark(20261228, 4, 900);
        assert_eq!(res.a2_floor_violations, 0);
        for s in &res.arm_summaries {
            assert!(s.max_budget_units_used <= 900);
        }
    }
}
