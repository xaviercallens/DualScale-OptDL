# WP9 Report — Level-3 Pentagonal-Hypermetric Degree-5 Rational SOS & Constructive Lean 4.26.0 Reflective Kernel up to N = 32

- **Pre-registration ID:** `DSDL-WP9-HYPERMETRIC-L3-01` (locked at tag `prereg/DSDL-WP9-HYPERMETRIC-L3-01` @ `dac9795` strictly before experiment code)
- **Epistemic status:** `proposed Tier A-arith + Tier B (awaiting cross-model Claude Code V2 verification and owner review)`
- **Deterministic summary SHA-256:** `1e1a7606966a4efdf78618dd67d15b00c1c460eed454a81ac3e805051a8255a0`
- **GPU VRAM used:** `0 MiB` (`<= 8 GB` local ceiling respected; CPU-only `float64` + `fractions.Fraction` + `OutwardIv` + standalone `Lean 4.26.0` kernel)

## 1. Exact 2-Square Degree-5 Pentagonal-Hypermetric Identity (Closing `LL-11`)

For any 5-clique $Q = (i_0, i_1, i_2, i_3, i_4)$ and vertex gauge signs $\tau \in \{-1, +1\}^5$, letting $\tilde{e}_1 = \sum_{a=0}^4 \tau_a s_{i_a}$, $\tilde{e}_3 = \sum_{0 \le a < b < c \le 4} \tau_a \tau_b \tau_c s_{i_a} s_{i_b} s_{i_c}$, and $\tilde{e}_5 = \prod_{a=0}^4 \tau_a s_{i_a}$:

$$2 + \sum_{0 \le a < b \le 4} \tau_a \tau_b s_{i_a} s_{i_b} \equiv \frac{1}{4}\bigl(\tilde{e}_1 - \tilde{e}_5\bigr)^2 + \frac{1}{32}\bigl(\tilde{e}_1 + \tilde{e}_3 + \tilde{e}_5\bigr)^2 \pmod{s_i^2 - 1}.$$

In $\mathbb{Q}[s_0,\dots,s_{N-1}]/(s_i^2 - 1)$, $\frac{1}{4}(\tilde{e}_1 - \tilde{e}_5)^2 = \frac{3}{2} + \frac{1}{2}\tilde{e}_2 - \frac{1}{2}\tilde{e}_4$ and $\frac{1}{32}(\tilde{e}_1 + \tilde{e}_3 + \tilde{e}_5)^2 = \frac{1}{2} + \frac{1}{2}\tilde{e}_2 + \frac{1}{2}\tilde{e}_4$, so all degree-4 terms $\pm\frac{1}{2}\tilde{e}_4$ cancel identically.

## 2. Headline Results (`H1`, `H3`, and Stated `K_7` Level-3 Limitation `LL-13`)

### 2.1 Canonical Hierarchy Boundary (`H3` — Closing `LL-11` & Exposing `K_7` Barrier `LL-13`)

| Benchmark | $N$ | $\|E\|$ | $E_{\text{gs,exact}}$ | $E_{\text{L2}}$ (Triangle+Shor) | $E_{\text{L3}}$ (Pentagonal+Triangle+Shor) | Residual Gap L2 | Residual Gap L3 | Outcome |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| `K_5` (antiferromagnetic 5-clique) | 5 | 10 | `-2.000000` | `-2.504883` | **`-2.000000`** | `0.504883` | **`0.000000`** | **`LL-11` CLOSED (`0.0` gap)** |
| `K5_EdgePaste_8` (two $K_5$ glued on edge) | 8 | 19 | `-4.000000` | `-5.012695` | **`-4.000000`** | `1.012695` | **`0.000000`** | **Chordal $K_5$-paste CLOSED** |
| **`K_7` (antiferromagnetic 7-clique, `LL-13`)** | **7** | **21** | **`-3.000000`** | **`-3.506836`** | **`-3.506836`** | **`0.506836`** | **`0.506836`** | **STATED LIMITATION: Level-3 heptagonal barrier (`>= 0.50` exact)** |

- **Exact dual PSD witness on `K_7` (`verify_k7_elliptope_dual_ceiling`):** $X = \frac{7}{6} I_7 - \frac{1}{6} \tau \tau^\top \succeq 0$ ($\operatorname{diag}(X) = \mathbf{1}$) achieves $\langle H_{K_7}, X \rangle = -3.500000$ while satisfying all $2^3$ signed triangle inequalities with slack $\ge +0.500000 > 0$ and all $2^5$ signed 5-clique pentagonal inequalities with slack $\ge +0.333333 > 0$, proving unconditionally that no nonnegative combination of degree-1 Shor, degree-3 triangle-parity, and degree-5 pentagonal-hypermetric squares can exceed $-3.50$ on symmetric $K_7$ (requiring Level-4 degree-7 heptagonal squares).

### 2.2 Scaled 100-Instance Non-Planar Frustrated Ising Study up to $N = 32$ (`H1`)

| Stratum ($25$ instances each, random $\mathbb{Z}_2$ gauges + dyadic boosts) | $N$ | $\|E\|$ | Mean Residual Gap L2 | Mean Residual Gap L3 | Mean Gain ($E_{\text{L3}} - E_{\text{L2}}$) | Near-Exact Fail Rate L2 ($\text{gap} > 0.15$) | Near-Exact Fail Rate L3 ($\text{gap} > 0.15$) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `K5_Bridge_16` ($3 \times K_5 + \text{bridges}$) | 16 | 33 | `1.302305` | **`0.000000`** | `+1.302305` | `1.0000` (25/25) | **`0.0000` (0/25)** |
| `K5_Chain_24` ($4 \times K_5 + C_4^- + \text{bridges}$) | 24 | 48 | `1.730742` | **`0.000000`** | `+1.730742` | `1.0000` (25/25) | **`0.0000` (0/25)** |
| `K5_Star_28` ($5 \times K_5 + K_3 + \text{star bridges}$) | 28 | 58 | `2.129688` | **`0.000000`** | `+2.129688` | `1.0000` (25/25) | **`0.0000` (0/25)** |
| **`K5_K7_Hybrid_32` ($2 \times K_5 + 3 \times K_7 + \text{bridges}$, `LL-13`)** | **32** | **88** | **`2.144668`** | **`1.287012`** | **`+0.857656`** | **`1.0000` (25/25)** | **`1.0000` (25/25, $K_7$ barrier)** |
| **Overall (`100` paired instances)** | **16–32** | **33–88** | **`1.826851`** | **`0.321753`** | **`+1.505098`** (`>= 1.20`) | **`1.0000`** (`>= 0.78`) | **`0.2500`** (`<= 0.38`, $\Delta = 0.7500$) |

- `valid_two_sided_brackets`: **`100 / 100`** ($E_{\text{L3}} \le E_{\text{gs,exact}} \le E_{\text{best,spin}} \le F_{\text{var,upper}}$).
- `dominance_over_l2_count`: **`100 / 100`** ($E_{\text{L3}} \ge E_{\text{L2}} - 0.05$).

## 3. Constructive Pure-`Bool` `Lean 4.26.0` Reflective Kernel Verification up to $N = 32$ (`H2`)

All `7 / 7` standalone `Lean 4.26.0` modules embedding `reflective_kernel_l3.txt` (`symDiffRight` + `monCmp` + `sqPolyAux` + `mergePoly`) compiled by kernel reduction (`rfl` on `checkSOSCert = true`) in **`26.2664 s` total** (`<= 28.0 s` pre-registered ceiling):

| Benchmark | $N$ | Certified $E_{\text{L3}}$ | `Lean 4.26.0` Kernel Time | `#print axioms` Output | `Classical.choice` | Trailing Sentinel |
|---|---:|---:|---:|---|---:|---|
| `K_5` | 5 | `-2.000000` | `1.9042 s` | `[propext, Quot.sound]` | `0` | Verified (`1` match) |
| `K5_EdgePaste_8` | 8 | `-4.000000` | `1.9969 s` | `[propext, Quot.sound]` | `0` | Verified (`1` match) |
| `K5_TwoBlock_10` | 10 | `-5.000000` | `1.8747 s` | `[propext, Quot.sound]` | `0` | Verified (`1` match) |
| `K5_Bridge_16` | 16 | `-9.250000` | `3.4889 s` | `[propext, Quot.sound]` | `0` | Verified (`1` match) |
| `K5_Chain_24` | 24 | `-13.375000` | `4.5904 s` | `[propext, Quot.sound]` | `0` | Verified (`1` match) |
| `K5_Star_28` | 28 | `-15.250000` | `5.8025 s` | `[propext, Quot.sound]` | `0` | Verified (`1` match) |
| `K5_SixBlock_32` | 32 | `-19.000000` | `6.6089 s` | `[propext, Quot.sound]` | `0` | Verified (`1` match) |

## 4. Negative Controls & Adversarial Fail-Closed Audits (`NC1`–`NC4`)

- **`NC1` (Unfrustrated Mattis $N = 32$, $|E| = 88$, 20 instances):** `20 / 20` verified brackets, `max_active_cut_weight = 0.000000` (`0` spurious pentagonal or triangle activations), `max_gap = 0.030273 <= 0.04`.
- **`NC2` + `NC3` (12 Adversarial Algebraic / Interval / Lean4 / `Classical.choice` / `#exit` Mutants):** `12 / 12` rejected fail-closed (`penalty_energy = 1000000.0`).
- **`NC4` (Exact Block-Tree DP vs Exhaustive $2^{16} = 65536$ Spin Enumeration + Bidirectional Oracle Disagreements):** `max_dp_vs_bruteforce_err = 0.0` across 12 gauged non-planar $N = 16$ instances; `2 / 2` injected Lean-vs-Python oracle mismatches rejected fail-closed (`code == "oracle-disagreement"`).
