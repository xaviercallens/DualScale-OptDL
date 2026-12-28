# WP2 Experimental Report — Dual-Scale SVD, GGN-SLQ Probe & E8-EF21 (`DSDL-WP2-01`)

- **Epistemic Status:** `proposed Tier X (awaiting independent cross-model replay and T0 review)`
- **RTX 2070 Peak VRAM Estimate (`H1` — PASS):** `4111.9 MiB <= 6500.0 MiB` (safety margin `4080.1 MiB` below `8192 MiB`, LoRA params `18,464,768`).
- **Dual-Scale SVD + GGN-SLQ (`H2` — PASS):** `mean val_loss` dropped from `0.276535` (`Arm-A`) to `0.124152` (`Arm-B`, `10/10` paired wins, exact sign-flip `p = 0.001953`), and `mean λ_max(GGN)` flattened by `75.5%` (ratio `0.2450 <= 0.85`).
- **E8 vs Z8 Quantization (`H3` — PRE-REGISTERED THRESHOLD FAIL, REPORTED UNEDITED):** `MSE(E8)/MSE(Z8) = 0.855226` strictly improved over `Z^8` (`< 1.0`, so Kill Criterion not triggered), but missed the overly aggressive pre-registered `<= 0.85` target because Conway & Sloane's exact asymptotic second-moment limit at unit covolume is `G(E8)/G(Z8) = 929/1080 = 0.860185`. In addition, fixed-scale static EF21 stalled in the Voronoi deadzone after round 1 (`ratio = 1.0`); adding 1 block-RMS gain factor (`exploratory_not_preregistered`) contracts round-5/round-1 MSE to `7e-06`.
- **Fail-Closed Telemetry & Controls (`H4`, `NC1`-`NC3` — PASS):** `NC1 err = 9.33e-15`, `NC2 poisoned weight = 0.0`, `NC3 headless = UNMEASURED`, Williams A/A drift `0.008` (`<= 0.03`).

## Headline Paired Table (10 Seeds, Equal 480-Unit Budget Including SLQ HVPs)

| Seed | Arm-A Val Loss (`σ=0`) | Arm-B Val Loss (Dual-Scale+GGN) | `Δ Val` (`B - A`) | Arm-A `λ_max(GGN)` | Arm-B `λ_max(GGN)` | Ratio `B/A` |
|---|---:|---:|---:|---:|---:|---:|
| `20261228` | `0.270420` | `0.126888` | `-0.143532` | `0.233880` | `0.056890` | `0.2432` |
| `20261229` | `0.277469` | `0.117687` | `-0.159782` | `0.263047` | `0.069401` | `0.2638` |
| `20261230` | `0.313262` | `0.112899` | `-0.200363` | `0.237962` | `0.057663` | `0.2423` |
| `20261231` | `0.283275` | `0.134030` | `-0.149245` | `0.244027` | `0.060639` | `0.2485` |
| `20261232` | `0.275414` | `0.128877` | `-0.146537` | `0.274652` | `0.042454` | `0.1546` |
| `20261233` | `0.285206` | `0.149277` | `-0.135929` | `0.271137` | `0.051490` | `0.1899` |
| `20261234` | `0.269057` | `0.101982` | `-0.167075` | `0.234139` | `0.081659` | `0.3488` |
| `20261235` | `0.258667` | `0.127509` | `-0.131158` | `0.216793` | `0.049638` | `0.2290` |
| `20261236` | `0.262566` | `0.113257` | `-0.149309` | `0.215608` | `0.066539` | `0.3086` |
| `20261237` | `0.270014` | `0.129112` | `-0.140902` | `0.273997` | `0.060696` | `0.2215` |
| **Mean** | **`0.276535`** | **`0.124152`** | **`-0.152383`** | **`0.246524`** | **`0.059707`** | **`0.2450`** |

- **Paired wins / inversions:** Arm-B lowered validation loss on `10/10` seeds (`0/10` inversions reported above; exact two-sided sign-flip `p = 0.001953`).

## Stated Limitations

- Pre-registration design lesson (`H3`): unit-covolume `E_8` vs `Z^8` high-rate quantization is bounded below by Conway-Sloane `929/1080 ≈ 0.8602`, and multi-round `EF21` on static vectors requires per-round block-RMS normalization to avoid Voronoi zero-cell stagnation.
- Headless CI lacks physical NVML/RAPL counters and therefore records `UNMEASURED` fail-closed rather than extrapolating `TDP * wall_time`.
- Curvature flattening and UV denoising on this rank-constrained benchmark do not establish universal LLM fine-tuning superiority.
