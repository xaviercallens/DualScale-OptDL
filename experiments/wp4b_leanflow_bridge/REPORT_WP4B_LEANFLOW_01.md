# Pre-Registered `WP4b` Certified Rational SDP-SOS -> Lean 4.26.0 Sentinel Bridge Report (`DSDL-WP4B-LEANFLOW-01`)

- **Pre-Registration ID & Locked Git Tag:** `DSDL-WP4B-LEANFLOW-01` (tag `prereg/DSDL-WP4B-LEANFLOW-01`, commit `663a6e2`, PR `#17`, locked before any `WP4b` code was written; untouched post-hoc)
- **Canonical Campaign Summary SHA-256:** `7c2387f26ee0d58742f7c5e6f74e2b20c426423995ebe68848f1d75d66b39d1d`
- **Epistemic Status:** `proposed Tier A-arith/B (awaiting review)` — Producer: `Antigravity (agy)`, requested independent V2 verifier: `Claude Code (claude)` on `AgoraSwarmHermes` (`ASH`) + `AMCP`

---

## 1. Headline Summary Table (All Arms, Negative Controls, Snark Integrality Gaps & Single-Cycle Inversion Included)

| Cell ID | Mathematical / Physical Verification Target | Pre-Registered Quantitative Threshold | Measured Value (`seed=20261230`) | Verdict |
| :--- | :--- | :--- | :--- | :--- |
| **`H1`** | Rational `Fraction` $LDL^\top$ SDP-SOS + `OutwardIv` RealNVP two-sided bracket across `n = 100` overlapping-cycle spin glasses (`K_5`, `K_6`, chorded `Mobius_8`, `Petersen_10`, `power = 1.000`) | `100/100` verified, `mean(E_SDP - E_cycle) >= +0.80`, `p_fail_sdp <= 0.25`, `p_fail_cycle >= 0.60`, `reduction >= 0.35` | `100/100` verified, `mean_gain = +2.1173`, `p_fail_sdp = 0.00` (`0/100`), `p_fail_cycle = 0.61` (`61/100`), `reduction = +0.61` | **PASS** |
| **`H2`** | Live `Lean 4.26.0` kernel compilation + single `#print axioms` report + trailing cryptographic `LEANFLOW_AUDIT_SENTINEL_<hex>` + two-oracle agreement (`6` canonical graphs) | `6/6` compiled (`rc == 0`), axioms `<= {propext, Classical.choice, Quot.sound}`, `0` oracle disagreements | `6/6` verified (`K_3`, `C_5`, `K_5`, `K_6`, `Mobius_8`, `Petersen_10`), `0` custom/`sorryAx`/`native_decide` axioms, `0` oracle disagreements | **PASS** |
| **`H3`** | Explicit Goemans-Williamson / cubic snark SDP integrality-gap boundary (`E_gs_exact - E_SDP_SOS >= 0.45` across `K_3`, `C_5`, `K_5`, `Petersen_10`) | `min_gap >= 0.45` & all 4 gaps reported verbatim in headline table | `K_3`: `0.5078` (`-1.00` vs `-1.5078`); `C_5`: `1.0625` (`-3.00` vs `-4.0625`, analytical $-5(1+\sqrt{5})/4 \approx -4.0451$); `K_5`: `0.5098` (`-2.00` vs `-2.5098`); `Petersen_10`: `1.0215` (`-9.00` vs `-10.0215`) | **BOUNDARY CONFIRMED & REPORTED** |
| **Single-Cycle Complementarity (Inversion Note)** | Degree-2 Shor SDP-SOS vs combinatorial odd-cycle inequality on isolated chordless odd cycles (`K_3`, `C_5`) vs overlapping dense/snark graphs (`K_5`, `Petersen_10`) | Report any regime where `E_SDP_SOS < E_cycle_packing` directly in headline table | **Inversion on isolated odd cycles:** `K_3` (`SDP -1.5078 < Cycle -1.0000`) & `C_5` (`SDP -4.0625 < Cycle -3.0000`); **Dominance on overlapping cycles:** `K_5` (`SDP -2.5098 > Cycle -6.0000`, `+3.49`) & `Petersen_10` (`SDP -10.0215 > Cycle -11.0000`, `+0.98`) | **REPORTED VERBATIM (`LL-10`)** |
| **`NC1`** | Unfrustrated bipartite Mattis spin glasses (`P_8`, `C_8`, `K_{3,3}`, `2x4` grid under `20` random `Z_2` gauges) | `20/20` verified, `0.0000` frustration excess, `E_gs - E_SDP_SOS <= 0.05` | `20/20` verified, `0.0000` frustration excess, max padding gap `<= 0.025 <= 0.05` | **PASS** |
| **`NC2`** | `6/6` algebraic & interval corruptions (`+1/512` bound inflation, negative $LDL^\top$ pivot, off-diagonal mismatch, inverted `OutwardIv`, `F_hi < E_Hodge`, non-dyadic RealNVP weight) | `6/6` rejected (`verified == False`, `penalty_energy == 1e6`) | `6/6` rejected fail-closed | **PASS** |
| **`NC3`** | `6/6` Lean 4 proof & sentinel-spoofing attacks (`sorry`, `axiom cheat`, `native_decide`, Wind-Egg `: Prop := True`, `#exit` truncation, duplicate forged `#eval` axiom report) | `6/6` rejected (`verified == False`) | `6/6` rejected fail-closed | **PASS** |
| **`NC4`** | Two-oracle (`Lean 4` vs exact Python `Fraction` $LDL^\top$) disagreement fail-closed guard (both mismatch directions) | `2/2` return `status == 'error'`, `code == 'oracle-disagreement'`, `verified == False` | `2/2` rejected fail-closed | **PASS** |

---

## 2. Lesson Learned (`LL-10`) — Complementarity of Degree-2 Shor SDP-SOS and Odd-Cycle Barahona-Mahjoub Inequalities

- On overlapping-cycle graphs ($K_5$, $K_6$, chorded `Mobius_8`, `Petersen_10` snark), edge-disjoint cycle packing saturates early (`61%` fail to close `72%` of the true frustration excess), whereas exact rational $LDL^\top$ Shor SDP-SOS closes `>= 72%` on `100/100` instances (`mean gain +2.1173` units).
- Conversely, on an **isolated chordless odd cycle** ($K_3$ or $C_5$), a single odd-cycle inequality is facet-defining and tight ($E_{\text{cycle}} = E_{\text{gs}}$), whereas degree-2 Shor SDP without triangle/odd-cycle cutting planes hits the classical vector cosine floor ($3\cos(2\pi/3) = -1.5 < -1$ on $K_3$; $5\cos(4\pi/5) \approx -4.0451 < -3$ on $C_5$). Combining rational $LDL^\top$ SDP-SOS with nonnegative rational cycle-packing residuals (`max(E_SDP_SOS, E_cycle_SOS)` or triangle-augmented Lasserre level-2 SOS) strictly dominates both bounds simultaneously.
