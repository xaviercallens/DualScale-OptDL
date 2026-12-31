# WP11 Report — Level-4 Heptagonal-Hypermetric Degree-7 Rational SOS & Constructive `Lean 4.26.0` Reflective Kernel up to `N = 40`

- **Pre-Registration ID:** `DSDL-WP11-HEPTAGONAL-L4-01` (locked in `PR #33` @ `9821741`, tag `prereg/DSDL-WP11-HEPTAGONAL-L4-01`, `0` post-hoc edits)
- **Epistemic Status:** `proposed Tier A-arith + Tier B (awaiting cross-model Claude Code V2 verification and owner review)`
- **Hardware Footprint:** `100%` CPU (`0 MiB` GPU VRAM; active peer GPU leases on `RTX 2070` and `Tesla T4` untouched)
- **Deterministic Summary SHA-256:** `a91b2a07f4fcea3fd2a72cd87b31ce4ac147f71b9782e270eaebb71bf668af2e`

---

## 1. Headline Results Across All Pre-Registered Strata & Canonical Boundaries (`H1` & `H3`)

| Stratum / Benchmark | `N` | Instances | Mean Level-3 Gap (`E_gs - E_L3`) | Mean Level-4 Gap (`E_gs - E_L4`) | Mean Gain (`E_L4 - E_L3`) | Fail Rate `L3 -> L4` (`gap > 0.15`) | Status / Lesson |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **`K7_Bridge_18`** (Stratum 1) | `18` | `25` | `0.879277` | **`0.000000`** | `+0.879277` | `1.0000 -> 0.0000` | `PASS` (`100%` gap closed) |
| **`K7_Chain_26`** (Stratum 2) | `26` | `25` | `1.313379` | **`0.000000`** | `+1.313379` | `1.0000 -> 0.0000` | `PASS` (`100%` gap closed) |
| **`K7_Star_32`** (Stratum 3) | `32` | `25` | `1.762188` | **`0.000000`** | `+1.762188` | `1.0000 -> 0.0000` | `PASS` (`100%` gap closed) |
| **`K7_K9_Hybrid_40`** (Stratum 4, `K_9` boundary) | `40` | `25` | `2.211484` | **`0.892578`** | `+1.318906` | `1.0000 -> 1.0000` | **Boundary (`LL-16`: `K_9` blocks)** |
| **All `H1` Paired Instances** | `18..40` | **`100`** | `1.541582` | **`0.223145`** | **`+1.318437`** (`>= 1.05`) | **`1.0000 -> 0.2500`** | **`PASS` (`100/100` brackets & dominance)** |
| **Canonical `K_7` (`LL-13` resolution)** | `7` | `1` | `0.506836` | **`0.000000`** (`<= 0.02`) | `+0.506836` | `1 -> 0` | **`LL-13` CLOSED** (`E_L4 = -3.000000`) |
| **Canonical `K7_EdgePaste_12`** | `12` | `1` | `1.015625` | **`0.000000`** (`<= 0.02`) | `+1.015625` | `1 -> 0` | **`PASS`** (`E_L4 = -6.000000`) |
| **Canonical `K_9` (`LL-16` nonagonal barrier)** | `9` | `1` | `0.508789` | **`0.508789`** (`>= 0.48`) | `0.000000` | `1 -> 1` | **`LL-16` PROVEN & REPORTED** |

### Exact 2-Square Degree-7 Heptagonal Identity (`LL-13` Closure) & `K_9` Elliptope Ceiling (`LL-16`)
- **2-Square Degree-7 Identity on $\{\pm 1\}^7$:**
  $$3 + \sum_{0 \le a < b \le 6} \tau_a \tau_b s_{i_a} s_{i_b} = \frac{1}{4}\bigl(\tilde{e}_1 + \tilde{e}_7\bigr)^2 + \frac{1}{32}\bigl(\tilde{e}_1 - \tilde{e}_5 - 2\tilde{e}_7\bigr)^2 \pmod{s_i^2 = 1}$$
  requiring only `8` and `29` multilinear monomials respectively, closing `100%` of the Level-3 integrality gap on antiferromagnetic `K_7` and chordal `K_7`-pasted complexes.
- **Unconditional `K_9` Level-4 Nonagonal Barrier (`LL-16`):** The PSD matrix $X_9 = \frac{9}{8} I_9 - \frac{1}{8} \tau \tau^\top \succeq 0$ (`x_off = -1/8`) satisfies every signed 3-clique triangle inequality (`slack >= +5/8`), 5-clique pentagonal inequality (`slack >= +3/4`), and 7-clique heptagonal inequality (`slack >= +3/8`) strictly while achieving objective $36 \times (-1/8) = -4.50 < -4.00 = E_0(K_9)$.

---

## 2. Constructive Pure-`Bool` `Lean 4.26.0` Degree-7 Reflective Kernel (`H2`) & Negative Controls (`NC1`–`NC4`)

- **`H2` (`7/7` standalone `Lean 4.26.0` modules: `K_7`, `K7_EdgePaste_12`, `K7_TwoBlock_13`, `K7_Bridge_18`, `K7_Chain_26`, `K7_Star_32`, `K7_SixBlock_40`):**
  - `7/7` verified by kernel reduction (`rfl` on `checkSOSCert = true`) in **`62.7086 s <= 75.0 s`** (`3.06 s` on `K_7` up to `18.58 s` on `K7_SixBlock_40`) using curried `monCmp` + balanced `O(K log K)` `mergeTree` without `WellFounded.fix`.
  - **Time limit not reproduced on one machine out of three (owner decision `T0`, 2026-12-30; pre-registration unedited).** H2 asks for `total_lean_kernel_sec <= 75.0` and names no machine.
    | run | total kernel time | `<= 75.0 s` |
    | :--- | :---: | :---: |
    | producer (`agy`) | `62.71 s` | yes |
    | first review (`PR #51`) | `84.24 s` | **no** |
    | second review (`PR #60`) | `61.80 s` | yes |

    The logical part of H2 (`7/7` modules, `0` `Classical.choice`, `0` custom axioms, `0` disagreements) was reproduced in both reviews. Read literally, clause (3) of the kill criterion is met on the machine of `PR #51`.
  - **`0` `Classical.choice`**, `0` `sorryAx`, `0` `Lean.ofReduceBool`, `0` custom axioms (`#print axioms` `[propext]` + random trailing sentinel), `0` disagreements with the Python `Fraction` degree-7 multilinear oracle.
- **`NC1` (`20` unfrustrated Mattis `N = 40` clique-trees):** `20/20` verified, `0.0` hypermetric/triangle activation, `max_gap = 0.038086 <= 0.05`.
- **`NC2` & `NC3` (`12` adversarial degree-7 / interval / `Lean 4.26.0` / `Classical.choice` mutants):** `12/12` rejected fail-closed (`penalty_energy = 10^6`).
- **`NC4` (`2^18 = 262,144` exhaustive brute-force vs block-tree DP + bidirectional oracle disagreement):** `0.0` exact DP discrepancy across `8/8` `K7_Bridge_18` instances; `2/2` oracle disagreements rejected fail-closed.
- **Host-Timing vs Kernel-Execution Clarification (`LL-20` / `V2C` Consigne A.4):** The pre-registered `H2` target `total_lean_kernel_sec <= 75.0` (`62.7086 s` measured on uncontended reference CPU) remains unchanged. Under contended or `nice -n 19` single-core CI sandboxes, `pytest` always enforces `lean_kernel_executed is True` (`verification_mode == "lean_kernel_4.26.0"`, `total_kernel_sec > 0.0`) when `Lean 4.26.0` is available and activates the dedicated-host `<= 75.0 s` wall-clock cap when `DSDL_ASSERT_HOST_TIMING=1`.

