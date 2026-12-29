# WP5b Offline Curved-Manifold Thomson & Delta-LoRA Report

- **Epistemic status:** `proposed Tier B/X (awaiting cross-model Claude Code V2 review)` — no tier promoted (`H-TIER`).
- **Ancestry:** Coach-clean offline extraction (`273 <= 400` Python LOC, `0` network calls, `0` structuring files) from `WP5` (`DSDL-UC-PUBLIC-01`, `PR #10`) pairing spherical Thomson Riesz $1/r$ symmetry-saddle escape + Euler–Gauss–Bonnet `12`-pentagon topology on $S^2$ with the `LL-19` `Delta-LoRA` multi-round Dual-Scale filtering fix.
- **Deterministic summary SHA-256:** `a3b91745b2ea5e577dd3a1d4c5fb53284dd396a9dc030f9ecd1f1fd159f67165`

## 1. Spherical $S^2$ Thomson Symmetry-Saddle Escape & Gauss–Bonnet `12`-Pentagon Law

| `N` | Exact `E_N*` (Wales & Ulker) | Saddle `||g^perp||_2` | Saddle `lambda_min(H^perp)` | First-Order Gap (`NC`) | Dual-Scale + Lanczos Gap | Pentagons / Hexagons | $\sum_i (6 - z_i)$ |
|---:|---:|---:|---:|---:|---:|---:|---:|
| `12` | `49.165253057933` | `2.52e-15` | `-1.108879` | `0.176435` | **`3.04e-10`** (`207` evals) | `12` / `0` | **`12`** |
| `24` | `223.347074051845` | `3.19e-13` | `-222.740197` | `79.490810` | **`3.99e-11`** (`861` evals) | `12` / `12` | **`12`** |
| `32` | `412.261274650949` | `8.08e-13` | `-538.203328` | `173.019037` | **`4.20e-10`** (`473` evals) | `12` / `20` | **`12`** |

- **Curved ($S^2$, $\chi = 2$) vs Flat ($T^2$, $\chi = 0$ in `WP13`) Contrast:** Unlike flat periodic tori where coherent elastic strain avoids disclinations (`WP13` `LL-18`), positive Gaussian curvature on $S^2$ enforces $\sum_{i=1}^N (6 - z_i) = 6 \chi(S^2) = 12$, requiring `12` pentagonal disclinations ($z_i = 5$) across all three polyhedral ground states.

## 2. Multi-Round Cumulative vs `Delta-LoRA` Dual-Scale Filtering (`LL-19`)

| Outer-Sync Filtering Regime (`20` rounds, persistent UV noise in modes `5..7`) | Relative Frobenius Error `||B A - W*||_F / ||W*||_F` |
|---|---:|
| Cumulative `dualscale_filter_lora(B, A, sigma)` (reproduces `WP5 UC1` over-damping) | `0.352474` |
| Unfiltered (`sigma = 0.0`, absorbs mini-batch UV noise) | `0.046259` |
| **`Delta-LoRA` increment filtering (preserves accumulated signal, damps UV increment/tail)** | **`0.010743`** |

## 3. Stated Limits

- Finite-$N$ ($N \in \{12, 24, 32\}$) numerical convergence to Cambridge Cluster Database values does not constitute a computer-assisted interval proof of global optimality on $S^2$ (proven rigorously only for $N = 5$ by Schwartz 2013; $N = 12$ Cohn–Kumar universal optimality holds on $S^2$ for sharp configurations).
