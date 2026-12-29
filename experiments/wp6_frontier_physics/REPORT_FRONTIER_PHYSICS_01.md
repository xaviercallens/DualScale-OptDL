# Pre-Registered Frontier Statistical Physics Report (`DSDL-PHYS-FRONTIER-01`)

- **Pre-Registration ID & Locked Git Tag:** `DSDL-PHYS-FRONTIER-01` (tag `prereg/DSDL-PHYS-FRONTIER-01`, commit `82dae91`, PR `#14`, pushed before any `WP6` code was written; untouched post-hoc)
- **Canonical Timing-Stripped Receipt SHA-256:** `019f180fa9ea851e11c8e09e7f6d32e06b2cde663a32c8829d1d6c3be7512245` (cross-LAPACK sign-canonicalized `eigh` & `QR`)
- **Epistemic Status:** `proposed Tier B/X (awaiting review)` — Producer: `Antigravity (agy)`, requested independent V2 verifier: `Claude Code (claude)` on `AgoraSwarmHermes` (`ASH`) + `AMCP`

---

## 1. Headline Summary Table (All Arms, Negative Controls, Retractions & Inversions Included)

Per `prereg-negative-results` (`LL-41` / `LL-42`), every pre-registered hypothesis, mandatory negative control, unfavourable ratio, and Kill-Criterion retraction appears directly in the headline table:

| Cell ID | Physical Law / Regime Tested | Pre-Registered Quantitative Threshold | Measured Value (`seed=20261229`) | Verdict |
| :--- | :--- | :--- | :--- | :--- |
| **`H1-A`** | 2-layer softplus jamming (`m=2`, `14 < 30`) vs quadratic Bezier mode connectivity (`m=24`, `168 > 30`, `12` seeds) | `loss_m2 >= 0.12`, `loss_m24 <= 0.015`, `B_lin >= 0.04`, `B_bez <= 0.02`, `B_bez / B_lin <= 0.25` | `loss_m2 = 0.1505`, `loss_m24 = 0.0057`, `B_lin = 0.9293`, `B_bez = 0.0187`, `ratio = 0.0202` (`49.6x` barrier collapse) | **PASS** |
| **`H1-B`** | Dual-Scale Gaussian RG escape (`sigma: 0.85 -> 0`) vs Mono-Scale (`sigma = 0`) across `n = 100` disordered `R^8` potentials (`power = 1.000`) | `p_fail_dual <= 0.28`, `p_fail_mono >= 0.55`, `p_fail_mono - p_fail_dual >= 0.27` | `p_fail_dual = 0.00` (`0/100`), `p_fail_mono = 1.00` (`100/100`), `reduction = +1.00` | **PASS** |
| **`NC1`** | Rademacher pure-noise generalization null (`m=24`, `20` seeds x `200` held-out spherical test points; analytical `0.5000 +/- 0.0079`) | `train_mse <= 0.03` AND `test_acc in [0.44, 0.56]` | `max_train_mse = 0.0017`, `mean_test_acc = 0.4905` | **PASS** |
| **`H2-A`** | Crooks (1999) detailed forward/reverse fluctuation theorem & Bennett Acceptance Ratio (BAR) MacKay Occam free energy (`3 ln 5 = 4.8283`, `2 x 25,000` trajectories) | `<W_F> - dF >= 0.25`, `<W_F> + <W_R> >= 0.48`, `slope in [0.90, 1.10]`, `\|dF_BAR - 4.8283\| <= 0.025` | `<W_F> - dF = +4.5218`, `<W_F> + <W_R> = +6.5166`, `slope = 1.0028`, `dF_BAR = 4.8311` (`err = 0.0028`) | **PASS** |
| **`H2-B`** | Exponential Fisher-Rao stiffness schedule `0.4 * 16^s` vs linear schedule at fast step `dt = 0.05` (`M = 12`, total `tau = 0.60 < tau_rel(0.4) = 1.25`) | `W_diss_geo / W_diss_lin <= 0.75` | `W_diss_lin = 14.1662`, `W_diss_geo = 14.4391`, **`ratio = 1.0193`** (`> 1.0` inversion!) | **FAIL — RETRACTED (`Kill Criterion` triggered on `H2-B`)** |
| **`NC2`** | Isospectral orthogonal rotation `H_1 = Q H_0 Q^T` (`det H_1 == det H_0 => dF_exact = 0.0000`) under dissipative center shift | `<W_F> >= 0.25` AND `\|dF_BAR\| <= 0.025` | `<W_F> = +1.0839`, `dF_BAR = -0.0197` | **PASS** |
| **`H3-A`** | Exact `2^36`-state tropical (`min-plus`) transfer-matrix `Z_2` Dirac-string linear confinement on `6x6` periodic torus `T^2` (`r in {1, 2, 3}`) | `E_gs(1) == -70.0`, `E_gs(2) == -68.0`, `E_gs(3) == -66.0` (`-72 + 2r` under random `Z_2` gauge) | `(-70.0, -68.0, -66.0)` exact across gauges | **PASS** |
| **`H3-B`** | `6x6` torus vortex pair (`r = 2`, `E_gs = -68.0`) across `n = 100` random `Z_2` vertex gauges (`HodgePIGNN` vs `StandardPIGNN`) | `drift <= 1e-12`, `mean_Std - mean_Hodge >= 2.0`, `mean_Hodge <= -65.5`, `noninferior >= 0.80` | `drift = 0.0` (**PASS**), `gain = +6.36` (`-64.00` vs `-57.64`, **PASS**), **`mean_Hodge = -64.00`** (`miss -65.5`), **`noninferior = 0.70`** (`miss 0.80`) | **PARTIAL (`2/4` sub-metrics PASS, `2/4` MISS)** |
| **`NC3`** | Mattis pure-gauge ferromagnetic torus (`r = 0`, `J_uv = s_u s_v`, `100` random `Z_2` gauges, `0` true frustration) | `frustrated == 0`, `Hodge == -72.0` (`std <= 1e-12`), `Standard >= -69.0` | `frustrated = 0`, `Hodge = -72.0000` (`std = 0.0`), `Standard = -63.7600` (`8.24`-unit gauge loss) | **PASS** |
| **`H4-A`** | `Z_2` gauge equivariance on dense all-to-all Sherrington-Kirkpatrick `K_24` (`276` edges, `40` Gaussian disorder seeds) | `max_z2_drift <= 1e-12` | `max_z2_drift = 0.0` | **PASS** |
| **`H4-B`** | Section-5 dense `SK_24` Overlap-Gap / homogeneous triangle-saturation boundary (`40` seeds, all 4 solvers + inversions reported) | `mean_PT <= mean_Hodge` documented; all 4 solvers & any `Hodge >= Standard` inversion reported in headline table | `PT = -15.9639` < `Greedy = -15.8128` < **`Standard = -14.4258` < `Hodge = -13.1260`** (`Hodge <= Std` on `30%` of seeds; `PT <= Hodge` on `100%`) | **BOUNDARY CONFIRMED & INVERSION REPORTED** |
| **`NC4`** | Fail-closed physics invariant guards: (a) Clausius sign corruption, (b) non-zero-sum Delorme-Poljak diagonal shift, (c) odd single vortex on closed `T^2` | `3/3` rejected with explicit `ValueError` | `3/3` rejected fail-closed (`0` silent acceptances) | **PASS** |

---

## 2. Post-Mortem Lessons (`LL-08` & `LL-09`) & Isolated Exploratory Diagnostic

### `LL-08` — Fast-Quench Deborah Breakdown of Sivak-Crooks Geodesic Scheduling (`H2-B` Retracted)
- **Pre-registered failure (`H2-B`):** At `M = 12, dt = 0.05`, total protocol duration is `tau = 0.60`, whereas the initial harmonic relaxation time at stiffness `k_0 = 0.4` is `tau_rel(k_0) = 1 / (2 k_0) = 1.25`, yielding Deborah number `De = tau_rel / tau = 2.083 > 1` (far outside the Sivak-Crooks `De << 1` linear-response regime). Keeping `k(s) = 0.4 * 16^s` soft early on leaves thermal variance unrelaxed before large terminal stiffness jumps (`ratio = 1.0193 > 0.75`). The `H2-B` fast-quench sub-claim is **retracted** per the pre-registered Kill Criterion.
- **Isolated `exploratory_not_preregistered` diagnostic:** Re-running the identical `12`-step schedules at `dt = 0.50` (`tau = 6.0`, `De = 0.208 < 1`, linear-response regime) yields `W_diss_lin = 3.4830` vs `W_diss_geo = 1.9697`, i.e., **`ratio = 0.5655` (`43.4%` dissipation reduction)**. Any future thermodynamic-metric scheduling claim must pre-register `De = tau_rel(k_min) / tau <= 0.3`.

### `LL-09` — Sparse Topological Frustration vs Dense All-to-All `SK_24` Cycle Saturation (`H3-B` & `H4-B`)
- **Sparse `T^2` (`H3-B`):** On sparse planar/toroidal lattices with localized `Z_2` vortices (`r = 2`), `HodgePIGNN` eliminates gauge variance (`std = 0.0`, `E = -64.00`) and improves mean energy by `+6.36` units over `StandardPIGNN` (`-57.64`), though deterministic relaxation settles one bond-pair above `-68.0` (`-64.0 > -65.5`).
- **Dense `K_24` (`H4-B`):** On all-to-all Sherrington-Kirkpatrick `K_24`, every edge participates uniformly in triangles, so local Hodge frustration density loses spatial contrast and deterministic 120-step continuous GNN relaxation underperforms both `StandardPIGNN` (`-13.13` vs `-14.43`) and `ParallelTempering_SA` (`-15.96`). This empirically substantiates Specification Section 5: Tier-A `Z_2` gauge equivariance prevents gauge artifacts on sparse frustrated complexes without bypassing dense spin-glass barriers.
