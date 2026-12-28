# WP1 — Formal Lean 4 Kernels (`DualScaleOptDL`)

| Field | Value |
|---|---|
| **Pre-registration** | [`prereg/DSDL-WP1-01.json`](../prereg/DSDL-WP1-01.json) (`tag: prereg/DSDL-WP1-01`) |
| **Toolchain** | `leanprover/lean4:v4.26.0` (core Lean 4 over `Rat` / `Int`, zero external dependencies) |
| **Epistemic Status** | **`[Proposed Tier A — awaiting independent cross-model replay and T0 review]`** |
| **Verification Command** | `python3 lean/scripts/verify_wp1_lean.py` |

## Modules

1. **[`DualScaleOptDL/DualScaleTrace.lean`](./DualScaleOptDL/DualScaleTrace.lean)** — Layer 3 self-dual U-bowl bound (`circle_dual_scale_ge_two`, `dualScaleVec_inv`, `dualScaleVec_ge`, `dualScaleVec_eq_iff`, and negative control `dualScale_two_gt_two`).
2. **[`DualScaleOptDL/FrustratedCycles.lean`](./DualScaleOptDL/FrustratedCycles.lean)** — WP1a Born doubled-space algebra, CSW CHSH exclusivity graph (`chsh_graph_frustration`, `α ≤ 3`), classical sign bound (`|S| ≤ 2`), rational Pythagorean Bell violation (`S = 14/5 > 2`), Tsirelson squared bound (`S² ≤ 8`), symplectic floor (`born_symplectic_floor_raises_threshold`, `S ≤ 8/3 - δ⁴/6` + non-vacuity witness at `δ = 3/5`), and full series-resistance equivalence (`vectors_le_signs_rat` and constructive stereographic `series_resistance_necessity_rat`).
3. **[`DualScaleOptDL/HodgeFrustration.lean`](./DualScaleOptDL/HodgeFrustration.lean)** — WP1b finite cellular 2-complexes, discrete Hodge operators (`grad`, `div`, `curl`, `curlAdj`, `hodgeLaplacian`), constructive algebraic Gram-Schmidt proof of **`hodge_decomposition_exists_unique`** (existence and uniqueness), `ℤ₂` gauge invariance (`isingEnergy_gauge_invariant`, `twistedDirichlet_gauge_invariant`), frustrated `K₃` positive control, balanced `P₃` tree negative control, and WP4b Anderson plaquette two-sided bracket (`plaquette_two_sided_bracket`).

## Explicit Limits

- All statements are proved over exact rationals (`Rat`) and integers (`Int`) in core Lean 4 without square roots (`Tsirelson` stated in squared form `S² ≤ 8`).
- Every headline theorem depends only on subsets of `{propext, Classical.choice, Quot.sound}` as checked mechanically by `lean/scripts/verify_wp1_lean.py`, alongside 11 counterfactual mutants (`M1`–`M11`) required to fail compilation (`11/11` killed).
- Formal algebraic identities do not by themselves establish empirical optimizer superiority (`Tier X`).
