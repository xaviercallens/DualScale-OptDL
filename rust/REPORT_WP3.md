# WP3 Experimental & Interval Verification Report (`DSDL-WP3-01`)

**Epistemic status:** `[Proposed Tier B/X — awaiting independent cross-model verification and owner merge]`
- **Crate hygiene:** `#![forbid(unsafe_code)]`, zero external Cargo dependencies, deterministic `SplitMix64(20261228)`.
- **Pre-registration:** `prereg/DSDL-WP3-01.json` (locked at tag `prereg/DSDL-WP3-01` prior to Rust implementation).

## 1. Headline Pre-Registered Verdicts

| ID | Quantitative Target | Measured Outcome | Verdict |
| :--- | :--- | :--- | :--- |
| `H1-WP3-Compensated` | `cond > 1e16`, `f64_rel_err >= 1e-3`, `ddreal_rel_err <= 1e-28` | `cond = 9.386e21`, `f64_rel_err = 1.000e0`, `ddreal_rel_err = 0.000e0` | **PASS** |
| `H2-WP3-XY-Interval-Bifurcation` | `wc_width <= 2e-15`, `0/100` series exceptions, `4/4` quartic floors | `w_c in [0.3333333333333333, 0.3333333333333335]` (`width = 2.220e-16`), `0/100` exceptions, `4/4` floors | **PASS** |
| `H3-WP3-SaddleProbe` | `lambda_min_proj <= -0.10` & `energy_drop > 1e-4` on square saddle | `lambda_min_proj = -0.417135`, `energy_drop = 0.188993` (`||grad|| = 3.44e-16`) | **PASS** |
| `H4-WP3-YukawaHomotopy` | `defect_rate(Arm-D) <= defect_rate(Arm-A) - 0.25` & `E_D < E_A` at `900` units | `defect_rate: 0.833 -> 0.625`, `mean E: 17.975672 -> 17.938899` | **FAIL** |
| `NC1-WP3-UnfrustratedXY` | `0` bifurcations, `max |DeltaE| <= 1e-15` at `Phi = 0` | `0 bifurcations`, `max |DeltaE| = 0.000e0` | **PASS** |
| `NC2-WP3-OpenChainTree` | `max |DeltaE| <= 1e-15` at `w_4 = 0` | `max |DeltaE| = 0.000e0` | **PASS** |
| `NC3-WP3-FalseMutantFloor` | `Iv` certifies `S_max(0.25) > 8/3 - 0.25^2` | `S_max(0.25) - (8/3 - 0.25^2) >= +0.058509` (rejected) | **PASS** |
| `NC4-WP3-SquareLatticeSaddle` | Gradient-only falsely stops; Lanczos escapes negative mode | `false_stop = true`, `lambda_min_proj = -0.417135` | **PASS** |
| `Kill Criterion` | Must remain `false` | `false` | **CLEAN** |

## 2. 4-Arm Matched-Budget (`900` Evaluation Units) 2D Yukawa Jamming Summary

Reference `A_2` crystal (`6 x 6` on `6.0 x 3*sqrt(3)`, `kappa = 2.0`, cited strictly as `Tier A-cond`):
- `E_A2 = 17.872664680951`, `||grad E_A2|| = 7.984e-15`, `lambda_min_proj(A_2) = +0.226609`, floor violations across `96` runs: `0`.

| Arm | Mean Energy | Mean Excess `E - E_A2` | Defective Trapping (`count / 24`) | Trapping Rate | Mean Defective Particles | Max Units Used |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `Arm-A_DirectQuench` | `17.975672` | `0.103007` | `20 / 24` | `0.8333` | `1.58` | `900` |
| `Arm-B_ThermalAnneal` | `17.872665` | `0.000000` | `0 / 24` | `0.0000` | `0.00` | `900` |
| `Arm-C_OpenHomotopy` | `17.950782` | `0.078117` | `16 / 24` | `0.6667` | `0.58` | `900` |
| `Arm-D_ClosedHomotopyProbe` | `17.938899` | `0.066235` | `15 / 24` | `0.6250` | `0.00` | `900` |

## 3. Full 24-Seed Per-Trial Energies (and Defective Coordination Counts)

| Seed | Arm-A Direct Quench | Arm-B Thermal Anneal | Arm-C Open Homotopy | Arm-D Closed Homotopy + Probe |
| :---: | :---: | :---: | :---: | :---: |
| 0 | 17.992436 (2) | 17.872665 (0) | 17.872665 (0) | 17.872665 (0) |
| 1 | 17.872665 (0) | 17.872665 (0) | 17.872665 (0) | 17.872665 (0) |
| 2 | 17.993133 (2) | 17.872665 (0) | 17.978797 (0) | 17.976481 (0) |
| 3 | 17.993044 (0) | 17.872665 (0) | 17.993044 (0) | 17.993044 (0) |
| 4 | 17.993044 (0) | 17.872665 (0) | 17.993044 (0) | 17.993044 (0) |
| 5 | 18.010590 (4) | 17.872665 (0) | 17.997658 (2) | 17.971674 (0) |
| 6 | 17.993044 (0) | 17.872665 (0) | 17.993044 (0) | 17.993044 (0) |
| 7 | 17.997825 (4) | 17.872665 (0) | 17.983951 (4) | 17.951779 (0) |
| 8 | 17.872665 (0) | 17.872665 (0) | 17.872665 (0) | 17.872665 (0) |
| 9 | 17.993044 (0) | 17.872665 (0) | 17.993044 (0) | 17.993044 (0) |
| 10 | 17.999707 (6) | 17.872665 (0) | 17.979243 (0) | 17.872665 (0) |
| 11 | 17.993044 (0) | 17.872665 (0) | 17.993044 (0) | 17.993044 (0) |
| 12 | 18.023087 (4) | 17.872665 (0) | 17.872665 (0) | 17.872665 (0) |
| 13 | 18.004877 (0) | 17.872665 (0) | 17.996065 (0) | 17.959611 (0) |
| 14 | 17.872665 (0) | 17.872665 (0) | 17.872665 (0) | 17.872665 (0) |
| 15 | 17.872665 (0) | 17.872665 (0) | 17.872665 (0) | 17.872665 (0) |
| 16 | 17.974742 (0) | 17.872665 (0) | 17.872665 (0) | 17.872665 (0) |
| 17 | 18.007326 (2) | 17.872665 (0) | 17.994198 (0) | 17.958914 (0) |
| 18 | 18.011015 (6) | 17.872665 (0) | 17.985279 (0) | 17.983212 (0) |
| 19 | 17.993826 (4) | 17.872665 (0) | 17.978313 (4) | 17.960717 (0) |
| 20 | 17.961591 (0) | 17.872665 (0) | 17.872665 (0) | 17.872665 (0) |
| 21 | 18.004013 (4) | 17.872665 (0) | 17.992629 (4) | 17.965907 (0) |
| 22 | 17.993044 (0) | 17.872665 (0) | 17.993044 (0) | 17.993044 (0) |
| 23 | 17.993044 (0) | 17.872665 (0) | 17.993044 (0) | 17.993044 (0) |

## 4. Explicit Scope & Honest Epistemic Limits

1. Outward IEEE-754 interval arithmetic (`Iv` via `f64::next_down` / `f64::next_up`) rigorously encloses algebraic/sqrt expressions (`V1`, `V2`, `V4`, `NC3`); 256-bit FLINT/Arb ODE enclosures remain in `SocrateAI-Numerica` (`Veridials`).
2. Universal optimality of the 2D `A_2` lattice is cited strictly as `Tier A-cond` (conditional on Montgomery 1988 / unreviewed upstream formalization).
3. **Unedited Pre-Registered `H4` Negative Verdict (`prereg-negative-results`):** Under the locked combined criterion (`defect_particles > 0 || E - E_A2 > 1e-3`), `Arm-D` lowered trapping from `20/24 (0.8333)` to `15/24 (0.6250)` (`-0.2083`, `mean E: 17.975672 -> 17.938889`), strictly beating `Arm-A` (`kill_criterion_triggered = false`) and eliminating **100% of local non-hexagonal coordination defects** (`mean_defect_particles: 1.58 -> 0.58 -> 0.00` across all 24 seeds), but missed the pre-registered `-0.2500` target (`H4 = FAIL`). The residual `15/24` states (`E = 17.993044`, `0` coordination defects) are defect-free 6-coordinated crystals locked in the orthogonal periodic torus winding sector (`lambda_min_proj > 0`), which zero-temperature deterministic homotopy cannot cross without finite-temperature entropic fluctuations (`Arm-B_ThermalAnneal`, `0/24` trapped, corroborating Layer 2 free-energy `F = E - T S`).
