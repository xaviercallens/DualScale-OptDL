# WP8 Experimental & Validated-Numerics Report — Wasserstein-2 Jump-Geodesic Resolution of `LL-08` & `c1_checker`-Hardened `OutwardIv` Probability-Flow Liouville ODE Enclosure (`DSDL-WP8-DEBORAH-C1FLOW-01`)

- **Pre-registration ID & Immutable Tag:** `DSDL-WP8-DEBORAH-C1FLOW-01` (tag `prereg/DSDL-WP8-DEBORAH-C1FLOW-01` @ `70d2833`, locked via `PR #22` before any `WP8` code was written; `0` post-hoc edits).
- **Epistemic Status:** `proposed Tier B + Tier X (awaiting cross-model Claude Code V2 verification and owner review)` — no tier is promoted by an AI session (`H-TIER`).
- **Deterministic Campaign Summary SHA-256:** `e0d0841efd1f578bd72c89e70da6710914f08fc2dd23f9b586d1064ae404743e`
- **Hardware Footprint:** `0 MiB` GPU VRAM (`100%` CPU execution; full 2-test `pytest` cold replay completes in `5.7 s`).

---

## 1. Headline Pre-Registered Results (`H1`, `H2`, `H3`, `NC1`–`NC4`)

All outcomes — including the sharp inversion of continuous non-jump Sivak–Crooks schedules at $\mathrm{De}_0 = 10.0$ (`1.4017x` Linear) and the irreducible ballistic sudden-switch limit at $\mathrm{De}_0 = 62.5$ (`0.9317x` Linear) — are reported directly in the headline tables below.

| Cell / Hypothesis | Pre-Registered Target | Measured Value | Verdict |
|---|---|---|---|
| **`H1(a)` — Slow low-Deborah (`De_0 = 0.3125`) Sivak–Crooks gain** | `SC / Lin <= 0.35` AND `SC / FR <= 0.90` | **`0.302823`** AND **`0.860972`** | **PASS** |
| **`H1(b)` — `LL-08` fast-quench (`De_0 = 2.0833`) $\mathcal{W}_2$ Schmiedl–Seifert rescue** | `SS / Lin <= 0.58` AND `SS / FR <= 0.75` | **`0.512588`** AND **`0.697148`** | **PASS** |
| **`H1(b)` — Excess-dissipation (`> 3.55`) batch failure reduction (`n = 100`)** | `p_fail_FR >= 0.75`, `p_fail_SS <= 0.35`, diff `>= 0.40` | **`0.8600` vs `0.0800`** (diff **`+0.7800`**) | **PASS** |
| **`H1(c)` — Jarzynski free-energy estimator unbiasedness (`De_0 = 2.0833`)** | `max_abs_bias <= 0.08` across all 4 schedules | **`0.008733`** (`exact = 2.079442`) | **PASS** |
| **`H2(a)` — Continuous non-jump Sivak–Crooks inversion (`De_0 = 10.0`)** | `SC / Lin >= 1.25` AND `SS / Lin <= 0.85` | **`1.401736`** (inversion!) AND **`0.775449`** | **PASS (BOUNDARY CONFIRMED)** |
| **`H2(b)` — Irreducible ballistic sudden-switch limit (`De_0 = 62.5`)** | `SS / Lin >= 0.88` reported in headline table | **`0.931736`** (`23.0855` vs `24.7769`) | **PASS (BOUNDARY CONFIRMED)** |
| **`H3` — Roadmap §5.2 Voie A `c1_checker` 2D Probability-Flow ODE** | `36 / 36` certified, `0` RK4 violations, `0 <= F_var.hi - F_exact <= 2.50` | **`36 / 36`**, **`0` violations**, gap **`1.311451`** | **PASS** |
| **`NC1` — Analytical 2D anisotropic OU Liouville control** | `25 / 25` certified, `0` analytical violations, `ell_width <= 0.02` | **`25 / 25`**, **`0` violations**, width **`0.0`** | **PASS** |
| **`NC2` — 6 `c1_checker` (`C2b/C2c/C3b/C4/C5/C6`) & Liouville mutants** | `6 / 6` rejected fail-closed (`penalty_energy = 1000000.0`) | **`6 / 6` rejected** | **PASS** |
| **`NC3` — Static isothermal zero-protocol control (`k_1 == k_0`)** | `max_abs_work == 0.0` AND `max_abs_jarzynski_df == 0.0` | **`0.0`** AND **`0.0`** | **PASS** |
| **`NC4` — Stochastic ensemble vs deterministic variance moment ODE** | `max_abs_diff <= 0.14` across `6,400` paths/schedule | **`0.119342`** | **PASS** |

---

## 2. Thermodynamic Regime Crossover Across Deborah Numbers (`LL-08` & `LL-12`)

For overdamped harmonic stiffness compression $k_0 = 0.20 \to k_1 = 12.80$ ($T_{\text{bath}} = 1.0$, $\Delta F = \frac{1}{2}\ln 64 = 2.079442$, `6,400` paired Brownian trajectories per schedule and horizon):

| Horizon $T_{\text{tot}}$ | Initial Deborah $\mathrm{De}_0 = \frac{1}{2 k_0 T_{\text{tot}}}$ | Linear $W_{\text{diss}}$ | Fisher–Rao $W_{\text{diss}}$ (`FR/Lin`) | Continuous Sivak–Crooks $W_{\text{diss}}$ (`SC/Lin`) | Finite-Time $\mathcal{W}_2$ Schmiedl–Seifert $W_{\text{diss}}$ (`SS/Lin`) | Physical Interpretation |
|---:|---:|---:|---:|---:|---:|---|
| **`8.00`** | `0.3125` | `1.810276` | `0.636714` (`0.3517`) | **`0.548193` (`0.3028`)** | **`0.477255` (`0.2636`)** | Quasi-static linear response: relaxation-weighted $k^{-3/2}$ Sivak–Crooks beats both Linear and Fisher–Rao |
| **`1.20`** | `2.0833` | `5.688761` | `4.182743` (`0.7353`) | `5.570176` (`0.9792`) | **`2.915993` (`0.5126`)** | **`LL-08` fast-quench point:** continuous Sivak–Crooks stalls (`0.979x`), while $\mathcal{W}_2$ boundary-jump geodesic cuts dissipation by `48.7%` |
| **`0.25`** | `10.0000` | `13.625334` | `15.392300` (`1.1297`) | **`19.099122` (`1.4017`)** | **`10.565756` (`0.7754`)** | **Non-jump inversion (`LL-12`):** lingering near small $k_0$ without an initial stiffness jump forces terminal compression at maximum variance $\Sigma(0) = T_{\text{bath}}/k_0$ |
| **`0.04`** | `62.5000` | `24.776863` | `26.206600` (`1.0577`) | `27.398976` (`1.1058`) | **`23.085491` (`0.9317`)** | **Ballistic sudden-switch floor:** when $T_{\text{tot}} \ll \tau_{\text{rel}}(k_1)$, no finite-time schedule avoids the sudden-switch work floor |

---

## 3. Roadmap §5.2 Voie A `c1_checker`-Hardened Probability-Flow Liouville ODE (`H3`, `NC1`, `NC2`)

For the 2D frustrated double-well Probability Flow ODE $\dot{x}_i = (1 - 2 s(t)) x_i - s(t)(x_i^3 + 0.35 x_{3-i})$ on $t \in [0, 0.60]$ ($K = 24$ Taylor-2 steps across $6 \times 6 = 36$ Gauss–Hermite latent nodes):
- **Variational Free-Energy Enclosure:** `F_var_interval = [-1.651504, -0.980002]`, upper-bounding the exact 2D quadrature Helmholtz free energy `F_exact = -2.291453` (`F_var.hi - F_exact = +1.311451 <= 2.50`).
- **Weyl-Monotone $2\times 2$ Symmetric Logarithmic Norm & Redundancy Gates:** Evaluating $\lambda_{\max}(S(U_k))$ at exact monotone interval endpoints eliminates `(S_11 + S_22)` vs `(S_11 - S_22)` interval dependency blowup, while `C2b` (5-point direct residual lower bound), `C2c` (polynomial defect bound), `C3b` (4-point Rayleigh quotient lower bound), `C4` (tube inclusion), `C5` (`gronwallBound`), `C6` (step continuity), and interval Liouville trace $-\Delta t \cdot \operatorname{tr} J_f(U_k)$ reject **6/6 adversarial mutants (`M1`–`M6`)** fail-closed (`penalty_energy = 1000000.0`).

---

## 4. Scope Limits & One-Command Cold Replay

1. **Quadratic vs Multi-Well Transport Scope:** Closed-form Schmiedl–Seifert boundary jumps apply to harmonic/Gaussian stiffness modes; non-Gaussian multi-well potentials require learned Probability-Flow ODEs (Voie A) or dyadic normalizing flows (Voie B).
2. **Unverified Reference Checker Boundary:** `verify_c1_liouville_flow` is an IEEE-754 outward-rounded Python reference checker (`proposed Tier B`), not a Lean-kernel-proved ODE solver.
3. **One-Command Cold Replay:**
   ```bash
   pytest -p no:cacheprovider -v experiments/wp8_deborah_c1_flow/test_deborah_c1_flow_study.py
   ```
