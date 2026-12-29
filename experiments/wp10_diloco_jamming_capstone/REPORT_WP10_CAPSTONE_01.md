# WP10 Report — Cross-Layer DiLoCo-LoRA Dual-Scale Dynamic-E8 Occam-ReBasin & 2D Periodic Yukawa Torus Thermal-Ewald Unjamming

- **Pre-registration ID:** `DSDL-WP10-DILOCO-REBASIN-JAMMING-01` (locked at tag `prereg/DSDL-WP10-DILOCO-REBASIN-JAMMING-01` @ `f816964` strictly before experiment code)
- **Epistemic status:** `proposed Tier X + Tier B-cond (awaiting cross-model Claude Code V2 verification and owner review)`
- **Deterministic summary SHA-256:** `624fd4759fc3700b18b0563ec02e91fe5dc30323d00b988f5cd725ca53dbdea4`
- **GPU VRAM used:** `0 MiB` (`<= 8 GB` local ceiling respected; CPU `float64` NumPy + fail-closed `EnergyMeter` / `OutwardIv`-compatible primitives)

## 1. Headline Results — Distributed 4-Worker DiLoCo-LoRA (`H1` & `H2`, Resolving `LL-05` & Exposing `LL-14`)

### 1.1 `LL-05` Voronoi Dead-Zone & GGN Curvature Audit (`H1`)

- **5-step EF21 residual contraction at target RMS `0.04`:**
  - Dynamic-RMS Conway-Sloane $E_8$-EF21: **`0.000005`** (`<= 0.08`, geometric contraction `> 99.999%`, `LL-05` resolved)
  - Static-scale $E_8$-EF21 (`scale = 0.65`): **`1.000000`** (`>= 0.84`, trapped inside origin Voronoi dead-zone)
- **Shapley-Joule monotone ratchet (`allocate_shapley_energy`):** assigns noisy high-Joule straggler Peer 3 weight `<= 0.04` on **`50 / 50`** straggler runs (`S2, S3`; **`75 / 75`** straggler-safe across `S1..S3`).
- **Merged GGN curvature trace (`estimate_ggn_occam_slq`):** Dual-Scale `sqrt_s`-balanced SVD reduces mean GGN trace from **`220.631302`** (Standard DiLoCo) to **`109.838592`** (`2.01x` flatter curvature).

### 1.2 Per-Stratum Validation MSE & `LL-14` Antipodal Factor-Symmetry Boundary (`100` Paired Runs, `60` Inner Steps/Worker)

| Stratum ($25$ paired 4-worker runs each) | Mean Val MSE (Standard) | Mean Val MSE (Dual-Scale Unaligned) | Mean Val MSE (Dual-Scale + `Re-Basin`) | Fail Rate (`> 0.22`) Standard | Fail Rate (`> 0.22`) DS Unaligned | Fail Rate (`> 0.22`) DS + `Re-Basin` | Outcome |
|---|---:|---:|---:|---:|---:|---:|---|
| `S1_UV_Clean` ($\sigma_{\text{UV}} = 0.85$, clean peers) | `0.334093` | **`0.045661`** | — | `0.9200` | **`0.0000`** | — | UV noise damped + dynamic $E_8$ |
| `S2_UV_Straggler` ($\sigma_{\text{UV}} = 0.95$ + Peer 3 straggler) | `0.717840` | **`0.089980`** | — | `1.0000` | **`0.0000`** | — | Straggler ratcheted (`50/50`) |
| `S3_NonIID_Straggler` (anisotropic covariate split + straggler) | `0.753377` | **`0.095846`** | — | `1.0000` | **`0.0000`** | — | Non-IID coherence preserved |
| **`S4_Antipodal_Gauge` (`(B, A)` vs `(B P_flip, P_flip^T A)`, `LL-14`)** | **`0.357279`** | **`1.027820`** | **`0.008507`** | **`0.9200`** | **`1.0000` (BARRIER)** | **`0.0000` (RESOLVED)** | **STATED LIMITATION `LL-14`: unaligned factor average spikes `18.28x`; $O(r^3)$ `Re-Basin` collapses to `0.53x`** |
| **Overall (`100` paired runs)** | **`0.540647`** | **`0.314827`** | — | **`0.9600`** (`>= 0.72`) | **`0.2500`** (`<= 0.36`, $\Delta = 0.7100$) | — | **All `H1` & `H2` targets met** |

- **Stated Limitation `LL-14` (`H2(a)`):** When distributed LoRA workers converge in opposite signed-permutation factor gauges $(B, A)$ vs $(B P_{\text{flip}}, P_{\text{flip}}^\top A)$ with $P_{\text{flip}} = \operatorname{diag}(-1,-1,1,1)$, naive parameter-space factor averaging **even with Dual-Scale SVD $\sigma(t)$** annihilates the top-2 IR columns (`mean_unaligned_barrier_ratio = 18.279005 >= 1.80`, worse than Standard's `0.357279` because static dead-zone freezing accidentally kept Standard near initialization). Applying $O(r^3)$ orthogonal Procrustes `Re-Basin` alignment $R_k = U V^\top$ from $\operatorname{svd}(A_0 A_k^\top + B_0^\top B_k)$ (`H2(b)`) collapses the barrier ratio to **`0.525081 <= 1.08`** (`mean_mse_rebasin = 0.008507`, `0 / 25` failures).

## 2. Headline Results — 2D 36-Particle Periodic Yukawa Torus (`H3`, Resolving `LL-06` & Exposing `LL-15`)

Strictly matched budget **`600` force evaluations per arm** (`max_evals_any_arm = 600`, `commensurate_floor_violations = 0` below $E_{A_2} = 17.872664680951$, cited strictly as `Tier A-cond` conditional on Montgomery 1988 / unreviewed upstream formalization):

| Torus Stratum ($20$ paired initial states each) | Box $L_x \times L_y$ | Direct $T=0$ Quench Trap Rate | Deterministic $T=0$ Ewald Trap Rate | $\mathcal{H}_1(\mathbb{T}^2)$ + Helmholtz Thermal-Ewald Trap Rate | Mean $E$ (Thermal-Ewald) | Outcome |
|---|---|---:|---:|---:|---:|---|
| `Y1_DualCluster_Void` (macroscopic void + local defects) | $6.0 \times 3\sqrt{3}$ | `0.8000` (16/20) | `0.7000` (14/20) | **`0.0000` (0/20)** | `17.872665` | Global $A_2$ crystal |
| `Y2_Orthogonal_Winding` ($90^\circ$ strained torus sector, `LL-06`) | $6.0 \times 3\sqrt{3}$ | `1.0000` (20/20) | `1.0000` (20/20) | **`0.0000` (0/20)** | `17.872665` | **`LL-06` CLOSED (`0/20` trapped)** |
| `Y3_Disclination_Dipole` (2 interstitial-vacancy pairs) | $6.0 \times 3\sqrt{3}$ | `0.7000` (14/20) | `0.5000` (10/20) | **`0.0000` (0/20)** | `17.872665` | 5-7 dipoles annihilated |
| **`Y4_Incommensurate_Sheared` (area-preserving shear, `LL-15`)** | **$5.44 \times 5.7311$** | **`1.0000` (20/20)** | **`1.0000` (20/20)** | **`1.0000` (20/20, BARRIER)** | **`17.906347`** | **STATED LIMITATION `LL-15`: geometric torus incommensurability** |
| **Overall (`80` paired runs)** | — | **`0.8750`** (`>= 0.72`) | **`0.8000`** (`>= 0.56`) | **`0.2500`** (`<= 0.36`, comm. **`0.0000`**) | — | **All `H3` targets met** |

## 3. Negative Controls & Fail-Closed Audits (`NC1`–`NC4`)

- **`NC1` (Conway-Sloane $E_8$ vs $\mathbb{Z}^8$ Equal-Covolume Gaussian Distortion across $40000 \times 8$ normals):** `mse_e8 / mse_z8 = 0.862393` inside `[0.835, 0.885]` (analytical $929 / 1080 \approx 0.860185$).
- **`NC2` ($\sigma = 0$ Exact QR-SVD Identity & Homogeneous Worker Zero-Barrier Control):** `max_frobenius_err = 5.81e-14 <= 1e-12`, `homogeneous_barrier_ratio = 1.000000000000`.
- **`NC3` (Ideal $A_2$ Crystal Cross-Language Stationarity vs Rust `WP3`):** `E_A2 = 17.872664680951` (`|Delta E| = 3.09e-13`), `||grad E_A2|| = 7.15e-15`, `defects = 0`.
- **`NC4` (6 Adversarial Energy / Shapley / Force-Budget / Negative-$\sigma$ Telemetry Corruptions):** `6 / 6` rejected fail-closed (`UNMEASURED` with `joules = None`, `weight = 0.0` monotone ratchet, budget violation rejection, and `ValueError`).
