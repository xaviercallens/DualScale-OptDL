/-!
# DualScaleOptDL.DualScaleTrace — Self-Dual U-Bowl Lower Bound over `Rat`

Core Lean 4 (`v4.26.0`, zero external dependencies).
Establishes the algebraic foundation of Layer 3 (Dual-Scale regularization):
1. `mul_self_nonneg` & `mul_self_eq_zero` over `Rat`.
2. `circle_dual_scale_ge_two` : for `0 < g`, `2 ≤ g + g⁻¹`.
3. `circle_dual_scale_eq_two_iff` : for `0 < g`, `g + g⁻¹ = 2 ↔ g = 1`.
4. `dualScaleVec_inv` : T-duality invariance `𝒟(g⁻¹) = 𝒟(g)`.
5. `dualScaleVec_ge` : `d`-dimensional U-bowl floor `2 * d ≤ ∑ (g_i + g_i⁻¹)` for positive diagonal metrics.
6. `dualScaleVec_eq_iff` : unique global minimizer at the self-dual point `g_i = 1` for all `i`.
7. `dualScale_two_gt_two` : negative control witnessing strict excess away from `g = 1`.

Epistemic status: `[Proposed Tier A — awaiting independent replay and T0 review]`.
What this module does NOT establish: any empirical convergence speed of a deep learning optimizer.
-/

namespace DualScaleOptDL.DualScaleTrace

/-- Every rational square is non-negative. -/
theorem mul_self_nonneg (x : Rat) : (0 : Rat) ≤ x * x := by
  rcases Rat.le_total (a := 0) (b := x) with h | h
  · exact Rat.mul_nonneg h h
  · have h' : (0 : Rat) ≤ -x := by grind
    have hmul := Rat.mul_nonneg h' h'
    grind

/-- A rational square vanishes if and only if the rational itself vanishes. -/
theorem mul_self_eq_zero (x : Rat) : x * x = 0 ↔ x = 0 := by
  constructor
  · intro h
    rcases Rat.mul_eq_zero.mp h with hx | hx <;> exact hx
  · intro h
    subst h
    grind

/-- If `0 < x` and `0 ≤ y` then `0 ≤ x * y`. -/
theorem mul_nonneg_of_pos_of_nonneg {x y : Rat} (hx : 0 < x) (hy : 0 ≤ y) : 0 ≤ x * y := by
  have hx0 : (0 : Rat) ≤ x := by grind
  exact Rat.mul_nonneg hx0 hy

/-- Strictly positive rationals are non-zero. -/
theorem ne_zero_of_pos {x : Rat} (hx : 0 < x) : x ≠ 0 := by
  intro h
  subst h
  grind

/-- Multiplicative inverse of a strictly positive rational is strictly positive. -/
theorem inv_pos_of_pos {g : Rat} (hg : 0 < g) : 0 < g⁻¹ := by
  have hne : g ≠ 0 := ne_zero_of_pos hg
  have hprod : g * g⁻¹ = 1 := Rat.mul_inv_cancel g hne
  rcases Rat.le_total (a := g⁻¹) (b := 0) with hle | hge
  · have hneg : (0 : Rat) ≤ -g⁻¹ := by grind
    have hm : (0 : Rat) ≤ g * (-g⁻¹) := mul_nonneg_of_pos_of_nonneg hg hneg
    have : g * (-g⁻¹) = -1 := by grind
    grind
  · have hinv_ne : g⁻¹ ≠ 0 := by
      intro hz
      rw [hz] at hprod
      grind
    grind

/-- Algebraic U-bowl identity: `(g + g⁻¹) - 2 = g⁻¹ * ((g - 1) * (g - 1))` for `g ≠ 0`. -/
theorem circle_ubowl_identity (g : Rat) (hne : g ≠ 0) :
    g + g⁻¹ - 2 = g⁻¹ * ((g - 1) * (g - 1)) := by
  have h1 : g * g⁻¹ = 1 := Rat.mul_inv_cancel g hne
  have h2 : g⁻¹ * g = 1 := by grind
  calc
    g + g⁻¹ - 2 = g + g⁻¹ - 2 * (g⁻¹ * g) := by rw [h2]; grind
    _ = g⁻¹ * (g * g) - 2 * (g⁻¹ * g) + g⁻¹ := by
          have : g⁻¹ * (g * g) = (g⁻¹ * g) * g := by grind
          rw [this, h2]; grind
    _ = g⁻¹ * ((g - 1) * (g - 1)) := by grind

/-- Circle Dual-Scale lower bound (`d = 1`): for every `0 < g`, `2 ≤ g + g⁻¹`. -/
theorem circle_dual_scale_ge_two (g : Rat) (hg : 0 < g) : (2 : Rat) ≤ g + g⁻¹ := by
  have hne : g ≠ 0 := ne_zero_of_pos hg
  have hinv : 0 < g⁻¹ := inv_pos_of_pos hg
  have hsq : (0 : Rat) ≤ (g - 1) * (g - 1) := mul_self_nonneg (g - 1)
  have hprod : (0 : Rat) ≤ g⁻¹ * ((g - 1) * (g - 1)) := mul_nonneg_of_pos_of_nonneg hinv hsq
  have hid := circle_ubowl_identity g hne
  grind

/-- Attainment and uniqueness on the circle: for `0 < g`, `g + g⁻¹ = 2 ↔ g = 1`. -/
theorem circle_dual_scale_eq_two_iff (g : Rat) (hg : 0 < g) :
    g + g⁻¹ = 2 ↔ g = 1 := by
  have hne : g ≠ 0 := ne_zero_of_pos hg
  have hinv_pos : 0 < g⁻¹ := inv_pos_of_pos hg
  have hinv_ne : g⁻¹ ≠ 0 := ne_zero_of_pos hinv_pos
  have hid := circle_ubowl_identity g hne
  constructor
  · intro h
    have h0 : g⁻¹ * ((g - 1) * (g - 1)) = 0 := by grind
    rcases Rat.mul_eq_zero.mp h0 with hleft | hright
    · exact absurd hleft hinv_ne
    · have hsub : g - 1 = 0 := (mul_self_eq_zero (g - 1)).mp hright
      grind
  · intro h
    subst h
    grind

/-- Dual-scale trace `𝒟(g) = ∑_{i=1}^d (g_i + g_i⁻¹)` for a `d`-dimensional diagonal metric. -/
def dualScaleVec : List Rat → Rat
  | [] => 0
  | g :: gs => (g + g⁻¹) + dualScaleVec gs

/-- T-duality invariance: inverting every scale leaves `dualScaleVec` invariant. -/
theorem dualScaleVec_inv (gs : List Rat) :
    dualScaleVec (gs.map (fun g => g⁻¹)) = dualScaleVec gs := by
  induction gs with
  | nil => rfl
  | cons g tail ih =>
    simp only [List.map_cons, dualScaleVec]
    have hinv : (g⁻¹)⁻¹ = g := by grind
    rw [hinv, ih]
    grind

/-- `d`-dimensional Dual-Scale U-bowl bound: `2 * d ≤ ∑_{i=1}^d (g_i + g_i⁻¹)`. -/
theorem dualScaleVec_ge (gs : List Rat) (hpos : ∀ g ∈ gs, (0 : Rat) < g) :
    2 * (gs.length : Rat) ≤ dualScaleVec gs := by
  induction gs with
  | nil =>
    simp only [dualScaleVec, List.length_nil]; grind
  | cons g tail ih =>
    have hg : (0 : Rat) < g := hpos g (by simp)
    have htail : ∀ x ∈ tail, (0 : Rat) < x := fun x hx => hpos x (by simp [hx])
    have h1 := circle_dual_scale_ge_two g hg
    have h2 := ih htail
    simp only [dualScaleVec, List.length_cons]
    have hlen : ((tail.length + 1 : Nat) : Rat) = (tail.length : Rat) + 1 := by grind
    rw [hlen]
    grind

/-- The `d`-dimensional bound `2 * d` is attained if and only if every scale equals `1`. -/
theorem dualScaleVec_eq_iff (gs : List Rat) (hpos : ∀ g ∈ gs, (0 : Rat) < g) :
    dualScaleVec gs = 2 * (gs.length : Rat) ↔ ∀ g ∈ gs, g = 1 := by
  induction gs with
  | nil =>
    simp only [dualScaleVec, List.length_nil]
    constructor
    · intro _ g hg; contradiction
    · intro _; grind
  | cons g tail ih =>
    have hg : (0 : Rat) < g := hpos g (by simp)
    have htail : ∀ x ∈ tail, (0 : Rat) < x := fun x hx => hpos x (by simp [hx])
    have h1 := circle_dual_scale_ge_two g hg
    have h2 := dualScaleVec_ge tail htail
    simp only [dualScaleVec, List.length_cons]
    have hlen : ((tail.length + 1 : Nat) : Rat) = (tail.length : Rat) + 1 := by grind
    rw [hlen]
    constructor
    · intro heq
      have hg_eq : g + g⁻¹ = 2 := by grind
      have htail_eq : dualScaleVec tail = 2 * (tail.length : Rat) := by grind
      have hg1 : g = 1 := (circle_dual_scale_eq_two_iff g hg).mp hg_eq
      have ht1 : ∀ x ∈ tail, x = 1 := (ih htail).mp htail_eq
      intro x hx
      simp only [List.mem_cons] at hx
      rcases hx with rfl | hmem
      · exact hg1
      · exact ht1 x hmem
    · intro hall
      have hg1 : g = 1 := hall g (by simp)
      have ht1 : ∀ x ∈ tail, x = 1 := fun x hx => hall x (by simp [hx])
      have hg_eq : g + g⁻¹ = 2 := (circle_dual_scale_eq_two_iff g hg).mpr hg1
      have htail_eq : dualScaleVec tail = 2 * (tail.length : Rat) := (ih htail).mpr ht1
      grind

/-- Negative control: away from the self-dual point (`g = 2`), the trace strictly exceeds `2`. -/
theorem dualScale_two_gt_two : (2 : Rat) < (2 : Rat) + (2 : Rat)⁻¹ := by
  grind

end DualScaleOptDL.DualScaleTrace
