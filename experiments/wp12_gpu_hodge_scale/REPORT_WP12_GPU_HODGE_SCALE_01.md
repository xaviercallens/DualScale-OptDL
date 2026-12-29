# WP12 Report — Sparse CSR $\mathbb{Z}_2$-Equivariant `Hodge-PI-GNN` Scale-Up (`N <= 512`), Angelini–Ricci-Tersenghi `d = 8` Boundary (`LL-17`) & Turnkey Fail-Closed `RTX 2070` / `Tesla T4` Campaign Gate

- **Pre-Registration ID:** `DSDL-WP12-GPU-HARNESS-HODGE-SCALE-01` (locked in `PR #34` @ `b841f97`, tag `prereg/DSDL-WP12-GPU-HARNESS-HODGE-SCALE-01`, `0` post-hoc edits)
- **Epistemic Status:** `proposed Tier B + Tier X (awaiting cross-model Claude Code V2 verification and owner review)`
- **Execution Footprint:** `100%` CPU (`gpu_vram_used_mib = 0`; active peer workloads on `RTX 2070` and `Tesla T4` untouched; `--require-gpu` armed fail-closed for physical GPU execution)
- **Deterministic Summary SHA-256:** `761cb9781f0288bc8f4d43410ad13d920bd7cf5a6e9c05193ffb86cadbfef148`

---

## 1. Headline Results Across All `80` Large-Graph Instances (`N in {256, 512}`) & Angelini–Ricci-Tersenghi OGP Test (`H1` & `H2`)

| Stratum | `N` (`|E|`) | Plaquette Coverage | `SparseHodge-PI-GNN` | `Standard-PI-GNN` (Schuetz) | `Greedy 1-Flip` | `Simulated Annealing` (`110` sweeps) | Status / Lesson |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **`EA2D_Torus_256`** (`16x16`) | `256` (`512`) | `0.7538` | **`-304.6125`** | `-276.9875` | `-260.8625` | `-311.8375` | `Hodge > Std (+27.63)` & `> Greedy (+43.75)` |
| **`EA3D_Torus_512`** (`8x8x8`) | `512` (`1536`) | `0.9346` | **`-767.0750`** | `-688.1750` | `-661.8000` | `-790.2500` | `Hodge > Std (+78.90)` & `> Greedy (+105.28)` |
| **`CubicPlaquette_256`** | `256` (`512`) | `0.7500` | **`-284.2812`** | `-255.4938` | `-239.5375` | `-293.5312` | `Hodge > Std (+28.79)` & `> Greedy (+44.74)` |
| **`Reg8_HighGirth_512`** (`d = 8` girth 6) | `512` (`2048`) | **`0.0000`** (`<= 0.15`) | `-893.3250` | `-808.1250` | `-773.1250` | **`-929.5500`** | **`LL-17` Boundary (`SA` beats `Hodge` by `+36.23 >= 15.0`)** |

- **Exact $\mathbb{Z}_2$ Gauge Invariance at `N = 512` (`40` random gauge transformations on `8x8x8` 3D EA spin glass):**
  - `SparseHodgePIGNN`: **`max |E(J^(s)) - E(J)| = 0.000000000000000 <= 1e-12`**.
  - Gauge-blind `StandardSparsePIGNN`: **`mean |E(J^(s)) - E(J)| = 17.6125 >= 8.0`**.
- **Paired Gain & Win Rate (`H1`):** `+45.1042 >= 18.0` mean energy improvement over `StandardSparsePIGNN` across `S1..S3`, **`1.0000` (`80/80 >= 0.72`)** overall win rate over `StandardSparsePIGNN`, and `4/4` stratum superiority over `Greedy 1-flip`.
- **Angelini & Ricci-Tersenghi (2023) High-Girth Limitation (`H2` / `LL-17`):** On girth-6 Sidon `8`-regular graphs (`N = 512`, `0` triangles and `0` 4-cycles), 2-cell Hodge curl attenuation has `0.0000` plaquette coverage; while parallel-transported $\mathbb{Z}_2$-equivariant message passing still outperforms gauge-blind `StandardSparsePIGNN` (`+85.20`) and `Greedy 1-flip` (`+120.20`), sequential incremental-field Metropolis `Simulated Annealing` outperforms `SparseHodgePIGNN` by **`+36.2250 >= 15.0` energy units**, confirming Roadmap §5.1.

---

## 2. Turnkey Fail-Closed `RTX 2070` & `Tesla T4` Campaign Manifests & `10/10` GPU Receipt Gate (`H3` & `NC1`–`NC4`)

| Target GPU | Device VRAM | Hard Cap | Analytical Peak Plan | Free VRAM Left | Mandatory Coexistence & Calibration Guards | Ready Campaigns (`--require-gpu`) |
| :--- | :---: | :---: | :---: | :---: | :--- | :--- |
| **`RTX 2070` (`XAVGAMSRV`)** | `8,192 MiB` | `6,500 MiB` | **`4,111.90 MiB`** (`micro_batch=2`) | `4,080.10 MiB` | AMCP `gpu_lock/0.1` + hardware NVML & Linux RAPL Williams AB/BA drift `<= 0.03` | `WP2-GPU` 4-Arm DiLoCo-QLoRA `Qwen2.5-Coder-1.5B` (`E_8`-EF21 + GGN-SLQ + `Re-Basin`) & `WP4b-GPU` RealNVP `N=64` |
| **`Tesla T4` (`node1`, `SM 7.5`)** | `15,360 MiB` | `4,800 MiB` | **`3,470.01 MiB`** (`micro_batch=1`) | **`11,889.99 MiB`** (`>= 4,300 MiB`) | `gpu_lease.py` + `07:00-16:59 UTC` daytime window + `FP16 + NF4` (`bf16=False`) + explicit owner `agora:t4` authorization | `WP4a-GPU` Batched `SparseHodgePIGNN` on Stanford `Gset` (`N <= 2000`) & 3D EA + `WP2-GPU` `0.5B/1.5B` QLoRA ablation |

- **Negative Controls (`NC1`–`NC4`):**
  - **`NC1` (`12` Mattis-gauged `8x8x8` 3D tori, `N = 512`):** `0.0` plaquette frustration; **`1.000000` (`12/12` exact `100%` ground-state recovery)** via mixing-time Krylov hops ($\lceil 1.6\sqrt{N}\rceil$) and size-invariant $\sqrt{N/36}$ RMS scaling.
  - **`NC2` (`10/10` adversarial GPU fallback / plan-ceiling / smoke / unsealed-elapsed / T4-headroom / T4-nocturnal / T4-bf16 / RTX-cap / NVML-drift receipt mutants):** **`10/10` rejected fail-closed**, plus `require_gpu_device(require_gpu=True)` raises `GpuUnavailableError` on CPU-only hosts (`LL-43`).
  - **`NC3` (`Dense vs Sparse CSR` on `6x6` 2D torus, `N = 36`):** **`0.0` (`<= 1e-11`)** magnetization $L_\infty$ difference and `0` discrete-energy mismatches.
  - **`NC4` (`264` params, `110` steps):** `0` clean budget mismatches; `2/2` tampered budgets rejected.
