/-
# DualScaleOptDL — Root Formal Kernel Entrypoint (`WP1`)

Imports and prints kernel axiom footprints for all headline theorems across:
1. `DualScaleOptDL.DualScaleTrace` (Layer 3 self-dual U-bowl floor)
2. `DualScaleOptDL.FrustratedCycles` (WP1a Born-CHSH, symplectic floor, series-resistance equivalence)
3. `DualScaleOptDL.HodgeFrustration` (WP1b constructive Hodge decomposition, `ℤ₂` gauge invariance, WP4b dual bracket)
-/

import DualScaleOptDL.DualScaleTrace
import DualScaleOptDL.FrustratedCycles
import DualScaleOptDL.HodgeFrustration

-- Axiom footprint audit (must depend only on subsets of {propext, Classical.choice, Quot.sound})
#print axioms DualScaleOptDL.DualScaleTrace.circle_dual_scale_ge_two
#print axioms DualScaleOptDL.DualScaleTrace.dualScaleVec_ge
#print axioms DualScaleOptDL.DualScaleTrace.dualScaleVec_eq_iff
#print axioms DualScaleOptDL.FrustratedCycles.chsh_graph_frustration
#print axioms DualScaleOptDL.FrustratedCycles.chsh_classical_bound
#print axioms DualScaleOptDL.FrustratedCycles.born_rational_violates_bell
#print axioms DualScaleOptDL.FrustratedCycles.born_tsirelson_sq_bound
#print axioms DualScaleOptDL.FrustratedCycles.born_symplectic_floor_raises_threshold
#print axioms DualScaleOptDL.FrustratedCycles.born_symplectic_floor_non_vacuous
#print axioms DualScaleOptDL.FrustratedCycles.vectors_le_signs_rat
#print axioms DualScaleOptDL.FrustratedCycles.series_resistance_necessity_rat
#print axioms DualScaleOptDL.HodgeFrustration.grad_div_adjoint
#print axioms DualScaleOptDL.HodgeFrustration.curl_curlAdj_adjoint
#print axioms DualScaleOptDL.HodgeFrustration.ker_hodgeLaplacian_iff_harmonic
#print axioms DualScaleOptDL.HodgeFrustration.hodge_decomposition_exists_unique
#print axioms DualScaleOptDL.HodgeFrustration.hodge_frustration_gauge_invariant
#print axioms DualScaleOptDL.HodgeFrustration.isingEnergy_gauge_invariant
#print axioms DualScaleOptDL.HodgeFrustration.twistedDirichlet_gauge_invariant
#print axioms DualScaleOptDL.HodgeFrustration.triangleK3_afm_frustrated
#print axioms DualScaleOptDL.HodgeFrustration.treeP3_always_balanced
#print axioms DualScaleOptDL.HodgeFrustration.treeP3_harmonic_trivial
#print axioms DualScaleOptDL.HodgeFrustration.plaquette_two_sided_bracket
