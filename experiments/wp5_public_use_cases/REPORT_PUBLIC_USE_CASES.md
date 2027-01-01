# WP5 Public Benchmark Report — `DSDL-UC-PUBLIC-01`

- **Epistemic status:** Proposed Tier B/X (`proposed Tier B` for exact rational dual & dyadic `OutwardIv` witnesses on real `BCQS/16` instances; `proposed Tier X` for empirical benchmarks on `mstz/optdigits`, Zenodo `10.5281/zenodo.22748040` Thomson sphere, `BCQS/36`, and Stanford `Gset G14`; awaiting independent Agora review).
- **Pre-registration:** `prereg/DSDL-UC-PUBLIC-01.json` (git tag `prereg/DSDL-UC-PUBLIC-01`, seed `20261228`).
- **Pinned public files verified:** `23/23` (`0` pickle files; environment `$HF_TOKEN` / `$ZENODO_TOKEN` Bearer auth with SHA-256 fail-closed gate).
- **Deterministic metrics SHA-256:** `61c08f25d190e2e8c06549115efbd40f60914d1803b4b58278790c181dc0a758`
- **Top-level pre-registered verdicts:** **`H1-UC1` `PARTIAL / FAIL`** (`3/4` sub-criteria PASS, `1/4` FAIL: clean GGN `lambda_max` ratio `1.1119 >= 1.0`, subsequently diagnosed and resolved in `WP5b` via incremental `Delta-LoRA`, `LL-19`) · `H2-UC2` `PASS` · `H3-UC3` `PASS` · `NC1–NC4` `PASS`.

## 1. Use Case 1 (`UC1`) — Federated Rank-8 LoRA + `E8-EF21` on Hugging Face `mstz/optdigits`

- **Dataset:** `mstz/optdigits` (`3,823` images of `8x8` handwritten digits, SHA-256 `e1b683cc211604fe8fd8c4417e6a69f31380e0c61d4af22e93cc21e9257ffedd`): `3,000` train (`3` honest shards of `1,000` digits) / `223` validation / `600` held-out test.
- **Energy telemetry (`NVML/RAPL`):** `UNMEASURED` (`joules=None` — fail-closed when physical counters are absent on cloud VM).

| Arm (`5` paired seeds, `1,616` LoRA params, `20x20` steps) | Held-Out Test Acc | GGN `lambda_max` | GGN `0.5 log det` | Byzantine Exclusion Rate |
|---|---:|---:|---:|---:|
| Clean `DualScale-SVD` (`sigma: 1.6 -> 0.25`) + `E8-EF21` | `0.9307` | `4.2056` | `-4934.94` | n/a |
| Clean `Mono-Scale` (`sigma = 0.0`) + `E8-EF21` (`NC2`) | `0.9687` | `3.7823` | `-5072.69` | n/a |
| Byzantine (1/4 sign-flip) `DualScale + Shapley Ratchet` | `0.9377` | — | — | `1.0000` |
| Byzantine (1/4 sign-flip) `Unratcheted FedAvg` (`NC2`) | `0.0990` | — | — | `0.0000` |

- **`H1-UC1` Pre-Registered Verdict:** `PARTIAL / FAIL (3/4 sub-criteria PASS, 1/4 FAIL)` — clean accuracy `0.9307 >= 0.90` (`PASS`), Byzantine exclusion `1.0000 >= 0.95` (`PASS`), Byzantine accuracy gain `+0.8387 >= +0.10` (`PASS`), **clean GGN `lambda_max` ratio `DualScale/MonoScale = 1.1119` (`FAIL`, target `< 1.0`)**.
- **Post-hoc root-cause diagnostic (`exploratory_not_preregistered`):** Compounding `dualscale_filter_lora` multiplicatively across all `20` outer sync rounds on the cumulative adapter `B @ A` (`prod_{r=0}^{19} exp(-sigma_r^2 (k/8)^2)`) over-damped modes `k >= 3`, leaving higher softmax uncertainty `diag(p) - p p^T` than `96.87%`-accurate Mono-Scale; applying a single consolidation envelope (`sigma = 0.25`) recovers test accuracy `0.9683` with GGN `lambda_max = 3.9586` and `0.5 log det = -5064.03`.

## 2. Use Case 2 (`UC2`) — J. J. Thomson Sphere (`Zenodo 10.5281/zenodo.22748040`) & Spherical Jamming

### 2A. Published `N = 5,000` Zenodo Configuration (`12,497,500` Pairs)

| Metric | Measured Value | Pre-Registered Target |
|---|---:|---:|
| Unit-sphere deviation `max_i | ||r_i||_2 - 1 |` | `2.220e-16` | `<= 1.0e-12` |
| Normalized tangential force `RMS(||g_i^perp||_2) / N` | `2.143e-07` | `<= 1.0e-05` |
| Coulomb energy `float64` Neumaier (`E_5000`) | `12304608.498272` | — |
| Kuijlaars-Saff (1998) asymptotic `E_KS(5000)` | `12304737.270701` | rel. err. `<= 1.0e-04` (`1.047e-05`) |
| Naive `float32` accumulation (`E_f32_naive`) | `12304586.000000` | drift `|f64 - f32| = 22.498 >= 0.1` |

### 2B. Cambridge Cluster Database Exact Optima & Symmetry Saddle Escape (`N in {12, 24, 32}`)

| `N` | Exact `E_N*` (Wales & Ulker) | Saddle `E_0` (`||g^perp||_2`) | Saddle `lambda_min(H^perp)` | First-Order No Probe (`NC3`) | DualScale + Hessian Probe | `|E - E_N*|` |
|---:|---:|---:|---:|---:|---:|---:|
| `12` | `49.1652530579` | `49.341688` (`2.5e-15`) | `-1.1089` | `49.341688` | `49.1652530576` | `3.04e-10` |
| `24` | `223.3470740518` | `302.837884` (`3.2e-13`) | `-222.7402` | `302.837884` | `223.3470740518` | `3.99e-11` |
| `32` | `412.2612746509` | `585.280311` (`8.1e-13`) | `-538.2033` | `585.280311` | `412.2612746505` | `4.20e-10` |

### 2C. Screened Yukawa-Thomson Spherical Jamming (`N = 64`, `kappa = 4.5`, `12` Paired Seeds)

| Arm (`420` matched energy+gradient evaluations) | Mean Final Energy | Std Dev | Win Count vs Direct Quench |
|---|---:|---:|---:|
| Direct `kappa = 4.5` Quench | `57.913080` | `0.013269` | baseline |
| Classical Thermal Langevin Anneal | `57.933249` | `0.025839` | reported side-by-side |
| Dual-Scale Screening Homotopy `kappa: 0 -> 4.5` + Hessian Probe | `57.912886` | `0.015016` | `4/12` |

- **`H2-UC2` Verdict:** `PASS`.

## 3. Use Case 3 (`UC3`) — Hugging Face `SecureFinAI-Lab` Spin Glasses & Stanford `Gset G14` Max-Cut

### 3A. Exact Two-Sided Dual + Dyadic `OutwardIv` Verification on `10/10` Real `BCQS/16` Spin Glasses

- **Verified dual/interval witnesses:** `10/10` (`status == 'VERIFIED'`, `penalty_energy == 0.0`).
- **Adversarial corruptions rejected (`NC4`):** `10/10` (`status == 'UNVERIFIED'`, `penalty_energy == 1e6`).
- **Mean dual bound tightening over trivial `-||J||_1`:** `+2.1703`.

| Instance | Packed Motifs | `-||J||_1` Floor | Verified `E_dual` | Exact `E_gs` | `F_var_upper` (`OutwardIv`) | Gate |
|---|---:|---:|---:|---:|---:|---|
| `HF_BCQS16_seed0` | `6` | `-13.36719` | `-12.08594` | `-11.19531` | `-10.05780` | `VERIFIED` |
| `HF_BCQS16_seed1` | `5` | `-13.41406` | `-11.63281` | `-10.94531` | `-9.83262` | `VERIFIED` |
| `HF_BCQS16_seed2` | `4` | `-13.50781` | `-12.22656` | `-11.88281` | `-10.66011` | `VERIFIED` |
| `HF_BCQS16_seed3` | `5` | `-14.50781` | `-12.46094` | `-11.24219` | `-10.09791` | `VERIFIED` |
| `HF_BCQS16_seed4` | `5` | `-15.17969` | `-12.77344` | `-11.97656` | `-10.75042` | `VERIFIED` |
| `HF_BCQS16_seed5` | `4` | `-14.46875` | `-12.26562` | `-11.60938` | `-10.43023` | `VERIFIED` |
| `HF_BCQS16_seed6` | `3` | `-13.46875` | `-11.90625` | `-11.85938` | `-10.64697` | `VERIFIED` |
| `HF_BCQS16_seed7` | `7` | `-14.10156` | `-10.96094` | `-10.35156` | `-9.28983` | `VERIFIED` |
| `HF_BCQS16_seed8` | `7` | `-17.80469` | `-12.66406` | `-12.66406` | `-11.37829` | `VERIFIED` |
| `HF_BCQS16_seed9` | `4` | `-15.92969` | `-15.07031` | `-13.49219` | `-12.11494` | `VERIFIED` |

### 3B. Multi-Solver Comparison on Real `BCQS/36` (`10` Instances) & Canonical `Stanford Gset G14` (`|V|=800, |E|=4,694`)

| Solver | `BCQS/36` Mean Ising Energy (lower is better) | `Gset G14` Cut (`3,064` best-known) | `G14` Ratio vs `3,064` | `Z_2` Gauge Drift / Spread (`20` trials) |
|---|---:|---:|---:|---:|
| `Standard PI-GNN` (`264` params, gauge-blind `NC4`) | `-23.3328` | `2967` | `0.9683` | spread `70.00` |
| `Hodge-PI-GNN` (`264` params, `Z_2`-equivariant + Dual-Scale) | `-25.6438` | `2988` | `0.9752` | drift `0.00e+00` |
| `Greedy (1-flip + 2-flip)` (classical baseline) | `-26.5750` | `2954` | `0.9641` | n/a |
| `Parallel Tempering SA` (classical baseline) | `-27.0750` | `3019` | `0.9853` | n/a |

- **`H3-UC3` Verdict:** `PASS`.
- **`NC1` Tamper Gate Verdict:** `PASS` (`FAIL-CLOSED [hf_ising_bcqs16_seed0] from cache:hf_ising_bcqs16_seed0.raw: sha256 9c0420d83452fb5c9f8842d7904e56f1f0e08227a80bd147d0cf7a6ab5ddcf92 != pinned 2e26`).

## 4. Stated Limitations (`Elenchus v2.0`)

1. **Classical local search & Parallel Tempering transparency:** As pre-registered following Angelini & Ricci-Tersenghi (*Nat. Mach. Intell.* 2023), classical `Greedy (1+2-flip)` and `Parallel Tempering SA` reach higher raw cuts on `Gset G14` than a 120-iteration continuous GNN relaxation without discrete post-polishing. What `Hodge-PI-GNN` establishes is exact `Z_2` spin-gauge invariance (`<= 1e-12` drift across `20` random gauges where `Standard PI-GNN` degrades under Mattis gauge scrambling) and consistent improvement over matched-parameter `Standard PI-GNN`.
2. **Hardware energy counters on cloud VMs:** `EnergyMeter` adheres strictly to fail-closed hardware accounting (`UNMEASURED` when physical `NVML`/`RAPL` registers are unexposed inside the remote VM) rather than substituting `TDP * wall_time`.
