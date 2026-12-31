# WP7 Experimental & Constructive Formal Report — Unified Lasserre Level-2 Triangle-Parity + Shor Rational SOS & Reflective `Lean 4.26.0` Multilinear Kernel (`DSDL-WP7-LASSERRE-REFLECT-01`)

- **Pre-registration ID & Immutable Tag:** `DSDL-WP7-LASSERRE-REFLECT-01` (tag `prereg/DSDL-WP7-LASSERRE-REFLECT-01` @ `edd3575`, locked via `PR #21` before any `WP7` code was written; `0` post-hoc edits).
- **Epistemic Status:** `proposed Tier A-arith + Tier B (awaiting cross-model Claude Code V2 verification and owner review)` — no tier is promoted by an AI session (`H-TIER`).
- **Deterministic Campaign Summary SHA-256:** `1e147177be9a72486a019789d944cfe9bd20980b85ee19d395db734c1c81afbb`
- **Hardware Footprint:** `0 MiB` GPU VRAM (`100%` CPU execution; standalone `Lean 4.26.0` constructive reflective kernel across all 8 benchmarks up to $N = 24$ completed in `23.413 s`).

---

## 1. Headline Pre-Registered Results (`H1`, `H2`, `H3`, `NC1`–`NC4`)

All outcomes, including the irreducible `K_5` 5-clique pentagonal hypermetric integrality barrier (`LL-11`), are reported directly in the headline tables below.

| Cell / Hypothesis | Pre-Registered Target | Measured Value | Verdict |
|---|---|---|---|
| **`H1` — Valid two-sided brackets (`N in {12, 16, 20, 24}`)** | `100 / 100` (`E_lasserre_sos <= E_gs_exact <= E_best_spin <= F_var_upper`) | **`100 / 100`** | **PASS** |
| **`H1` — Dominance over both Shor SDP & Cycle Packing** | `100 / 100` within rational pivot clearance `0.05` | **`100 / 100`** | **PASS** |
| **`H1` — Mean dual tightening (`E_lasserre_sos - E_shor_sos`)** | `>= +0.6000` energy units | **`+0.901021`** | **PASS** |
| **`H1` — Near-tight (`< 94.5%`) closure failure rate** | `p_fail_lasserre <= 0.40`, `p_fail_shor >= 0.75`, diff `>= 0.35` | **`0.0700` vs `0.9900`** (diff **`+0.9200`**) | **PASS** |
| **`H2` — Constructive reflective `Lean 4.26.0` kernel (`N = 3..24`)** | `8 / 8` verified by `rfl` (`<= 25.0 s` dedicated host), `0` `Classical.choice`, `0` custom/`sorryAx` | **`8 / 8`** in **`23.413 s`** dedicated (`~28–32 s` under shared `nice -n 19`; timing cap gated behind `DSDL_ASSERT_HOST_TIMING=1`), axioms `<= {propext, Quot.sound}` (`0` `Classical.choice`) | **PASS (logical; timing host-dependent)** |
| **`H3(a)` — `LL-10` Odd-cycle & girth-5 snark gap closure** | `max_gap <= 0.03` on `K_3, C_4^-, C_5, Petersen_10` | **`0.0000`, `0.0000`, `0.0000`, `0.022461`** (`max = 0.022461`) | **PASS** |
| **`H3(b)` — `K_5` pentagonal hypermetric barrier (`LL-11`)** | `gap_lasserre >= 0.48` reported in headline table | **`0.504883`** (`E_gs = -2.0` vs `E_lasserre = E_shor = -2.504883`) | **PASS (BOUNDARY CONFIRMED)** |
| **`NC1` — Unfrustrated Mattis-gauged grids (`N in {16, 24}`)** | `20 / 20` verified, `active_triangle_weight == 0.0`, `max_gap <= 0.04` | **`20 / 20`**, weight **`0.0`**, max gap **`0.000000`** | **PASS** |
| **`NC2` — 6 multilinear / virtual-chord / interval corruptions** | `6 / 6` rejected fail-closed (`penalty_energy = 1000000.0`) | **`6 / 6` rejected** | **PASS** |
| **`NC3` — 6 Lean 4 AST / Wind-Egg / `#exit` / sentinel attacks** | `6 / 6` rejected fail-closed (`verified == False`) | **`6 / 6` rejected** | **PASS** |
| **`NC4` — Exact column/block DP vs `2^N` & two-oracle guard** | `max_abs_err == 0.0` (`N in {12, 16}`) & `2 / 2` oracle mismatches rejected | **`0.0`** (`16 / 16`) & **`2 / 2` rejected** (`code = oracle-disagreement`) | **PASS** |

---

## 2. Stratum Breakdown Across Roadmap §5.3 Sizes (`N in {12, 16, 20, 24}`)

| Stratum (`25` paired instances each) | Vertices $N$ | Edges $|E|$ | Mean Shor Gap Closure | Mean Unified Lasserre+Shor Closure | Mean Dual Tightening (`E_lasserre - E_shor`) |
|---|---:|---:|---:|---:|---:|
| **`EA_3x4` (open planar spin-glass grid)** | `12` | `17` | `76.58%` | **`99.48%`** | **`+0.678301`** |
| **`EA_4x4` (open planar spin-glass grid)** | `16` | `24` | `78.34%` | **`98.93%`** | **`+0.794336`** |
| **`EA_4x5` (open planar spin-glass grid)** | `20` | `31` | `75.99%` | **`98.16%`** | **`+1.237851`** |
| **`K5_Chain_24` (4 non-planar $K_5$ blocks + 4-cycle)** | `24` | `48` | `92.02%` | **`95.32%`** | **`+0.893594`** |

---

## 3. Canonical `LL-10` Closure vs `LL-11` Pentagonal Hypermetric Obstruction (`H3`)

Every frustrated cycle $C = (v_0, \dots, v_{k-1})$ of odd or even length $k \ge 3$ with $\prod_{e \in C} \operatorname{sgn}(J_e) = -1$ decomposes via $k - 3$ telescoping virtual chords $(v_0, v_2), \dots, (v_0, v_{k-2})$ into $k - 2$ exact degree-3 parity squares:
$$(|C| - 2) + \sum_{p=0}^{k-1} \sigma_p s_{v_p} s_{v_{p+1}} = \frac{1}{4}\sum_{r=1}^{k-2}\bigl(\tau_{r,1} s_{a_r} + \tau_{r,2} s_{b_r} + \tau_{r,3} s_{c_r} + \tau_{r,1}\tau_{r,2}\tau_{r,3} s_{a_r} s_{b_r} s_{c_r}\bigr)^2 \ge 0 \pmod{s_i^2 = 1}.$$

| Canonical Graph | $N$ | Exact Ground State $E_{\text{gs}}$ | Shor Degree-2 SOS $E_{\text{Shor}}$ | Unified Lasserre+Shor SOS $E_{\text{Lasserre}}$ | Shor Gap | Unified Lasserre Gap | Mechanism / Elenchus Boundary |
|---|---:|---:|---:|---:|---:|---:|---|
| **`K_3` (triangle)** | `3` | `-1.000000` | `-1.502930` | **`-1.000000`** | `0.502930` | **`0.000000`** | Single cubic parity square closes 100% of vector cosine gap |
| **`C_4_minus` (frustrated plaquette)** | `4` | `-2.000000` | `-2.832031` | **`-2.000000`** | `0.832031` | **`0.000000`** | 1 virtual diagonal chord (`2` cubic squares) closes $2\sqrt{2} - 2$ gap |
| **`C_5` (chordless pentagon)** | `5` | `-3.000000` | `-4.050293` | **`-3.000000`** | `1.050293` | **`0.000000`** | 2 virtual chords (`3` cubic squares) resolve `LL-10` odd-cycle gap |
| **`Petersen_10` (girth-5 cubic snark)** | `10` | `-9.000000` | `-10.009766` | **`-9.022461`** | `1.009766` | **`0.022461`** | 12 virtual-chord-triangulated pentagons (`mu = 1/4` each) close 97.8% of snark gap |
| **`K_5` (complete 5-clique — `LL-11`)** | `5` | `-2.000000` | `-2.504883` | **`-2.504883`** | `0.504883` | **`0.504883`** | **Irreducible Level-2 obstruction:** symmetric elliptope point $X_{ij} = -1/4$ lies strictly inside all triangle metric inequalities ($1 - 3/4 = +1/4 > 0$), requiring Level-3 degree-5 pentagonal hypermetric inequalities |

---

## 4. Scope Limits & Verification Commands

1. **Constructive Reflective Scope:** Each generated `Lean 4.26.0` module proves `∀ s : Nat → Bool, eNum ≤ Int.ofNat 1 * evalIsing s edges` via `checkSOSCert_sound` and pure-`Bool` multilinear reduction (`rfl` on `isEmptyPoly`), printing `#print axioms` subset of `{propext, Quot.sound}` without `Classical.choice`. This certifies the algebraic dual lower bound for each instance; it does not eliminate higher-level hypermetric integrality gaps (`K_5`, `LL-11`).
2. **One-Command Cold Replay:**
   ```bash
   pytest -p no:cacheprovider -v experiments/wp7_lasserre_reflective_sos/test_lasserre_reflective_sos.py
   ```
