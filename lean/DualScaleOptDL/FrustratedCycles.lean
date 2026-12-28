/-
# DualScaleOptDL.FrustratedCycles — Born Geometry, CHSH, Symplectic Floor & Series-Resistance Equivalence

Core Lean 4 (`v4.26.0`, zero external dependencies) over `Rat` and `Int`.
Formalizes WP1a:
1. Born doubled-space algebra (`BornVec`, `eta`, `omega`, `H`, `J`) and T-duality symmetries.
2. Combinatorial frustration of the CSW exclusivity graph `Ci_8[1,4]` (`α ≤ 3`) and classical Bell-CHSH bound (`|S| ≤ 2`).
3. Rational Pythagorean Bell violation (`S = 14/5 > 2`) and general Tsirelson squared bound (`S² ≤ 8`).
4. Hermitian Cauchy-Schwarz (`H² + ω² ≤ H·H`), three-step identity, symplectic floor threshold shift
   `S_(1,1,1,1/3) ≤ 8/3 - δ⁴/6`, and explicit rational non-vacuity witness at `δ = 3/5`.
5. Exact series-resistance criterion on weighted 4-cycles:
   - Sufficiency (`vectors_le_signs_rat`): `1/w₁ + 1/w₂ + 1/w₃ ≤ 1/w₄ → S_w ≤ w₁ + w₂ + w₃ - w₄`
     (including `one_third_rat` at `(1, 1, 1, 1/3)`).
   - Constructive Necessity (`series_resistance_necessity_rat`): `1/w₄ < 1/w₁ + 1/w₂ + 1/w₃ → ∃`
     `H`-unit vectors strictly beating `w₁ + w₂ + w₃ - w₄`, proved without square roots via
     stereographic rational unit-circle rotations.

Literature credit: unweighted CHSH/Tsirelson is classic (Tsirelson 1980); the weighted `(Φ = π)`
threshold matches Lawson, Linden & Popescu (`arXiv:1011.6245`).
Epistemic status: `[Proposed Tier A — awaiting independent replay and T0 review]`.
-/

import DualScaleOptDL.DualScaleTrace

namespace DualScaleOptDL.FrustratedCycles

open DualScaleOptDL.DualScaleTrace

/-! ## Part 1 : Born Doubled-Space Algebra (`V = ℚ² × ℚ²`) -/

structure BornVec where
  x  : Rat × Rat
  xt : Rat × Rat
  deriving DecidableEq, Repr

def dot2 (a b : Rat × Rat) : Rat := a.1 * b.1 + a.2 * b.2

def norm2 (a : Rat × Rat) : Rat := dot2 a a

def add (u v : BornVec) : BornVec :=
  ⟨(u.x.1 + v.x.1, u.x.2 + v.x.2), (u.xt.1 + v.xt.1, u.xt.2 + v.xt.2)⟩

def sub (u v : BornVec) : BornVec :=
  ⟨(u.x.1 - v.x.1, u.x.2 - v.x.2), (u.xt.1 - v.xt.1, u.xt.2 - v.xt.2)⟩

/-- T-duality involution exchanging primal (`x`) and dual (`xt`) sectors. -/
def J (v : BornVec) : BornVec := ⟨v.xt, v.x⟩

/-- Neutral `O(2,2)` metric `η`. -/
def eta (u v : BornVec) : Rat := dot2 u.x v.xt + dot2 u.xt v.x

/-- Symplectic form `ω`. -/
def omega (u v : BornVec) : Rat := dot2 u.x v.xt - dot2 u.xt v.x

/-- Positive-definite generalized metric `H`. -/
def H (u v : BornVec) : Rat := dot2 u.x v.x + dot2 u.xt v.xt

theorem J_involutive (v : BornVec) : J (J v) = v := rfl

theorem eta_eq_H_J (u v : BornVec) : eta u v = H u (J v) := rfl

theorem H_symm (u v : BornVec) : H u v = H v u := by
  simp only [H, dot2]; grind

theorem eta_J_invariant (u v : BornVec) : eta (J u) (J v) = eta u v := by
  simp only [eta, J, dot2]; grind

theorem H_J_invariant (u v : BornVec) : H (J u) (J v) = H u v := by
  simp only [H, J, dot2]; grind

theorem omega_J_anti_invariant (u v : BornVec) : omega (J u) (J v) = -omega u v := by
  simp only [omega, J, dot2]; grind

theorem H_self_nonneg (u : BornVec) : (0 : Rat) ≤ H u u := by
  simp only [H, dot2]
  have h1 := mul_self_nonneg u.x.1
  have h2 := mul_self_nonneg u.x.2
  have h3 := mul_self_nonneg u.xt.1
  have h4 := mul_self_nonneg u.xt.2
  grind

/-! ## Part 2 : Combinatorial Frustration (`Ci_8[1,4]`, `α ≤ 3`) & Classical Sign Bounds -/

def chshAdj (i j : Fin 8) : Bool :=
  let d := (i.val + 8 - j.val) % 8
  d == 1 || d == 4 || d == 7

def inSetNat (m : Nat) (i : Fin 8) : Bool :=
  (m >>> i.val) % 2 == 1

def isIndependentNat (m : Nat) : Bool :=
  (List.finRange 8).all fun i =>
    (List.finRange 8).all fun j =>
      !(inSetNat m i && inSetNat m j && chshAdj i j)

def setCardNat (m : Nat) : Nat :=
  (List.finRange 8).countP (inSetNat m)

theorem chsh_graph_frustration_factored :
    ∀ (q r : Fin 16), isIndependentNat (16 * q.val + r.val) = true →
      setCardNat (16 * q.val + r.val) ≤ 3 := by
  decide

/-- Stability number of the CSW CHSH exclusivity graph `Ci_8[1,4]` is at most `3`. -/
theorem chsh_graph_frustration (m : Fin 256) :
    isIndependentNat m.val = true → setCardNat m.val ≤ 3 := by
  have hq : m.val / 16 < 16 := by omega
  have hr : m.val % 16 < 16 := by omega
  have hdecomp : 16 * (m.val / 16) + m.val % 16 = m.val := Nat.div_add_mod m.val 16
  intro hind
  have h := chsh_graph_frustration_factored ⟨m.val / 16, hq⟩ ⟨m.val % 16, hr⟩
  dsimp at h
  rw [hdecomp] at h
  exact h hind

def spin (b : Bool) : Int := if b then 1 else -1

def chshClassical (a0 a1 b0 b1 : Bool) : Int :=
  spin a0 * spin b0 + spin a0 * spin b1 + spin a1 * spin b0 - spin a1 * spin b1

/-- Classical Bell-CHSH bound `|S| ≤ 2` over deterministic `±1` assignments. -/
theorem chsh_classical_bound (a0 a1 b0 b1 : Bool) :
    (-2 : Int) ≤ chshClassical a0 a1 b0 b1 ∧ chshClassical a0 a1 b0 b1 ≤ 2 := by
  cases a0 <;> cases a1 <;> cases b0 <;> cases b1 <;> decide

def spinRat (b : Bool) : Rat := if b then 1 else -1

def weightedSignCycle (w1 w2 w3 w4 : Rat) (a0 a1 b0 b1 : Bool) : Rat :=
  w1 * (spinRat a0 * spinRat b0) +
  w2 * (spinRat a0 * spinRat b1) +
  w3 * (spinRat a1 * spinRat b0) -
  w4 * (spinRat a1 * spinRat b1)

/-- When `w4` is the weakest link (`0 ≤ w4 ≤ w1, w2, w3`), every `±1` assignment is bounded by `w1 + w2 + w3 - w4`. -/
theorem weighted_signs_le (w1 w2 w3 w4 : Rat)
    (hw4 : 0 ≤ w4) (h1 : w4 ≤ w1) (h2 : w4 ≤ w2) (h3 : w4 ≤ w3)
    (a0 a1 b0 b1 : Bool) :
    weightedSignCycle w1 w2 w3 w4 a0 a1 b0 b1 ≤ w1 + w2 + w3 - w4 := by
  cases a0 <;> cases a1 <;> cases b0 <;> cases b1 <;>
    simp only [weightedSignCycle, spinRat] <;> grind

/-! ## Part 3 & 4 : Rational Bell Violation & Tsirelson Squared Bound (`S² ≤ 8`) -/

def bornCHSHOf (u0 u1 v0 v1 : BornVec) : Rat :=
  eta u0 v0 + eta u0 v1 + eta u1 v0 - eta u1 v1

def u0_bell : BornVec := ⟨(1, 0), (0, 0)⟩
def u1_bell : BornVec := ⟨(0, 1), (0, 0)⟩
def v0_bell : BornVec := ⟨(0, 0), (3 / 5, 4 / 5)⟩
def v1_bell : BornVec := ⟨(0, 0), (4 / 5, -3 / 5)⟩

/-- Rational Pythagorean unit vectors achieve `S = 14/5 = 2.8 > 2`, strictly violating Bell's bound. -/
theorem born_rational_violates_bell :
    H u0_bell u0_bell = 1 ∧ H u1_bell u1_bell = 1 ∧
    H v0_bell v0_bell = 1 ∧ H v1_bell v1_bell = 1 ∧
    bornCHSHOf u0_bell u1_bell v0_bell v1_bell = 14 / 5 ∧
    (2 : Rat) < bornCHSHOf u0_bell u1_bell v0_bell v1_bell := by
  simp only [H, bornCHSHOf, eta, u0_bell, u1_bell, v0_bell, v1_bell, dot2]
  refine ⟨by grind, by grind, by grind, by grind, by grind, by grind⟩

/-- Cauchy-Schwarz inequality `(H u v)² ≤ H u u * H v v` via the 4D Lagrange identity. -/
theorem H_cauchy_schwarz_sq (u v : BornVec) :
    (H u v) * (H u v) ≤ H u u * H v v := by
  let d12 := u.x.1 * v.x.2 - u.x.2 * v.x.1
  let d13 := u.x.1 * v.xt.1 - u.xt.1 * v.x.1
  let d14 := u.x.1 * v.xt.2 - u.xt.2 * v.x.1
  let d23 := u.x.2 * v.xt.1 - u.xt.1 * v.x.2
  let d24 := u.x.2 * v.xt.2 - u.xt.2 * v.x.2
  let d34 := u.xt.1 * v.xt.2 - u.xt.2 * v.xt.1
  have hlag :
      H u u * H v v - (H u v) * (H u v) =
        d12 * d12 + d13 * d13 + d14 * d14 + d23 * d23 + d24 * d24 + d34 * d34 := by
    simp only [H, dot2, d12, d13, d14, d23, d24, d34]; grind
  have h1 := mul_self_nonneg d12
  have h2 := mul_self_nonneg d13
  have h3 := mul_self_nonneg d14
  have h4 := mul_self_nonneg d23
  have h5 := mul_self_nonneg d24
  have h6 := mul_self_nonneg d34
  grind

theorem H_parallelogram (a b : BornVec) :
    H (add a b) (add a b) + H (sub a b) (sub a b) = 2 * H a a + 2 * H b b := by
  simp only [H, add, sub, dot2]; grind

theorem bornCHSHOf_eq_H_split (u0 u1 v0 v1 : BornVec) :
    bornCHSHOf u0 u1 v0 v1 =
      H u0 (add (J v0) (J v1)) + H u1 (sub (J v0) (J v1)) := by
  simp only [bornCHSHOf, eta, H, J, add, sub, dot2]; grind

/-- Tsirelson squared upper bound: `S² ≤ 8` for all `H`-unit vectors in Born geometry. -/
theorem born_tsirelson_sq_bound (u0 u1 v0 v1 : BornVec)
    (hu0 : H u0 u0 = 1) (hu1 : H u1 u1 = 1)
    (hv0 : H v0 v0 = 1) (hv1 : H v1 v1 = 1) :
    (bornCHSHOf u0 u1 v0 v1) * (bornCHSHOf u0 u1 v0 v1) ≤ 8 := by
  let wp := add (J v0) (J v1)
  let wm := sub (J v0) (J v1)
  have hsplit : bornCHSHOf u0 u1 v0 v1 = H u0 wp + H u1 wm :=
    bornCHSHOf_eq_H_split u0 u1 v0 v1
  have hcs0 : (H u0 wp) * (H u0 wp) ≤ H wp wp := by
    have h := H_cauchy_schwarz_sq u0 wp
    rw [hu0] at h
    grind
  have hcs1 : (H u1 wm) * (H u1 wm) ≤ H wm wm := by
    have h := H_cauchy_schwarz_sq u1 wm
    rw [hu1] at h
    grind
  have hpara : H wp wp + H wm wm = 4 := by
    have hp := H_parallelogram (J v0) (J v1)
    rw [H_J_invariant, H_J_invariant, hv0, hv1] at hp
    grind
  have ham :
      2 * ((H u0 wp) * (H u0 wp) + (H u1 wm) * (H u1 wm)) -
        (H u0 wp + H u1 wm) * (H u0 wp + H u1 wm) =
        (H u0 wp - H u1 wm) * (H u0 wp - H u1 wm) := by grind
  have hdiff := mul_self_nonneg (H u0 wp - H u1 wm)
  rw [hsplit]
  grind

/-! ## Part 5 : Symplectic Floor (`S_(1,1,1,1/3) ≤ 8/3 - δ⁴/6`) & Non-Vacuity Witness -/

/-- Hermitian Cauchy-Schwarz inequality `(H u w)² + (ω u w)² ≤ H u u * H w w` on `ℚ² × ℚ²`. -/
theorem H_omega_cauchy_schwarz_sq (u w : BornVec) :
    (H u w) * (H u w) + (omega u w) * (omega u w) ≤ H u u * H w w := by
  let R := (u.x.1 * w.x.2 - u.xt.1 * w.xt.2) - (u.x.2 * w.x.1 - u.xt.2 * w.xt.1)
  let M := (u.x.1 * w.xt.2 + u.xt.1 * w.x.2) - (u.x.2 * w.xt.1 + u.xt.2 * w.x.1)
  have hlag :
      H u u * H w w - ((H u w) * (H u w) + (omega u w) * (omega u w)) = R * R + M * M := by
    simp only [R, M, H, omega, dot2]; grind
  have hR := mul_self_nonneg R
  have hM := mul_self_nonneg M
  grind

theorem eta_omega_bound (u v : BornVec) :
    (eta u v) * (eta u v) + (omega u (J v)) * (omega u (J v)) ≤ H u u * H v v := by
  have h := H_omega_cauchy_schwarz_sq u (J v)
  rw [← eta_eq_H_J, H_J_invariant] at h
  exact h

/-- If `x * x ≤ y * y` and `0 ≤ y` then `x ≤ y`. -/
theorem le_of_sq_le_sq_nonneg {x y : Rat} (hsq : x * x ≤ y * y) (hy : 0 ≤ y) : x ≤ y := by
  rcases Rat.le_total (a := x) (b := y) with hle | hge
  · exact hle
  · have hsum : 0 ≤ x + y := by grind
    have hdiff : 0 ≤ x - y := by grind
    have hprod : 0 ≤ (x - y) * (x + y) := Rat.mul_nonneg hdiff hsum
    have hid : (x - y) * (x + y) = x * x - y * y := by grind
    have h0 : x * x = y * y := by grind
    have hprod0 : (x - y) * (x + y) = 0 := by grind
    rcases Rat.mul_eq_zero.mp hprod0 with h1 | h2 <;> grind

theorem eta_le_one_sub_half_delta_sq (u v : BornVec) (δ : Rat)
    (hu : H u u = 1) (hv : H v v = 1)
    (hδ_le : δ * δ ≤ 1) (hfloor : δ * δ ≤ (omega u (J v)) * (omega u (J v))) :
    eta u v ≤ 1 - (δ * δ) / 2 := by
  have hb := eta_omega_bound u v
  rw [hu, hv] at hb
  have hd4 : (0 : Rat) ≤ (δ * δ) * (δ * δ) := mul_self_nonneg (δ * δ)
  have h4 : (2 * eta u v) * (2 * eta u v) ≤ (2 - δ * δ) * (2 - δ * δ) := by
    have hid : (2 - δ * δ) * (2 - δ * δ) - 4 * (1 - δ * δ) = (δ * δ) * (δ * δ) := by grind
    grind
  have hpos2 : (0 : Rat) ≤ 2 - δ * δ := by grind
  have h2le : 2 * eta u v ≤ 2 - δ * δ := le_of_sq_le_sq_nonneg h4 hpos2
  have hdiv : (δ * δ) / 2 * 2 = δ * δ := by
    change ((δ * δ) * (2 : Rat)⁻¹) * 2 = δ * δ
    have : (2 : Rat)⁻¹ * 2 = 1 := by grind
    grind
  grind

def bornWeightedOneThird (u0 u1 v0 v1 : BornVec) : Rat :=
  eta u0 v0 + eta u0 v1 + eta u1 v0 - (1 / 3 : Rat) * eta u1 v1

theorem born_three_step_identity (a b c d : BornVec) :
    3 * (H (sub a b) (sub a b) + H (sub b c) (sub b c) + H (sub c d) (sub c d))
      - H (sub a d) (sub a d) =
    H (sub (sub a b) (sub b c)) (sub (sub a b) (sub b c)) +
    H (sub (sub b c) (sub c d)) (sub (sub b c) (sub c d)) +
    H (sub (sub a b) (sub c d)) (sub (sub a b) (sub c d)) := by
  simp only [H, sub, dot2]; grind

theorem born_weighted_one_third_gap (u0 u1 v0 v1 : BornVec)
    (hu0 : H u0 u0 = 1) (hu1 : H u1 u1 = 1)
    (hv0 : H v0 v0 = 1) (hv1 : H v1 v1 = 1) :
    (2 - eta u0 v1 - eta u0 v0) * (2 - eta u0 v1 - eta u0 v0) ≤
      6 * ((8 / 3 : Rat) - bornWeightedOneThird u0 u1 v0 v1) := by
  let a := J v1
  let b := u0
  let c := J v0
  let d := u1
  have ha : H a a = 1 := by dsimp [a]; rw [H_J_invariant]; exact hv1
  have hc : H c c = 1 := by dsimp [c]; rw [H_J_invariant]; exact hv0
  have hnorm : ∀ x y : BornVec, H (sub x y) (sub x y) = H x x - 2 * H x y + H y y := by
    intro x y; simp only [H, sub, dot2]; grind
  have h83 : (6 : Rat) * (8 / 3 : Rat) = 16 := by
    change (6 : Rat) * (8 * (3 : Rat)⁻¹) = 16
    have : (3 : Rat) * (3 : Rat)⁻¹ = 1 := Rat.mul_inv_cancel 3 (by decide)
    grind
  have h13 : (6 : Rat) * (1 / 3 : Rat) = 2 := by
    change (6 : Rat) * (1 * (3 : Rat)⁻¹) = 2
    have : (3 : Rat) * (3 : Rat)⁻¹ = 1 := Rat.mul_inv_cancel 3 (by decide)
    grind
  have hgap :
      6 * ((8 / 3 : Rat) - bornWeightedOneThird u0 u1 v0 v1) =
        3 * (H (sub a b) (sub a b) + H (sub b c) (sub b c) + H (sub c d) (sub c d))
          - H (sub a d) (sub a d) := by
    rw [hnorm a b, hnorm b c, hnorm c d, hnorm a d, ha, hu0, hc, hu1]
    simp only [bornWeightedOneThird, eta_eq_H_J, a, b, c, d]
    rw [H_symm (J v1) u0, H_symm (J v0) u1, H_symm (J v1) u1]
    grind
  rw [hgap, born_three_step_identity a b c d]
  let w := sub (sub a b) (sub b c)
  have hcs := H_cauchy_schwarz_sq b w
  rw [hu0] at hcs
  have hbw : H b w = eta u0 v1 + eta u0 v0 - 2 := by
    have h1 : H b w = H b a + H b c - 2 * H b b := by
      simp only [w, H, sub, dot2]; grind
    rw [h1, hu0]
    simp only [eta_eq_H_J, a, b, c]; grind
  have hn1 := H_self_nonneg (sub (sub b c) (sub c d))
  have hn2 := H_self_nonneg (sub (sub a b) (sub c d))
  rw [hbw] at hcs
  have hsq_eq :
      (eta u0 v1 + eta u0 v0 - 2) * (eta u0 v1 + eta u0 v0 - 2) =
        (2 - eta u0 v1 - eta u0 v0) * (2 - eta u0 v1 - eta u0 v0) := by grind
  grind

/-- Symplectic floor `δ` raises the threshold strictly above `w = 1/3`: `S ≤ 8/3 - δ⁴/6`. -/
theorem born_symplectic_floor_raises_threshold (u0 u1 v0 v1 : BornVec) (δ : Rat)
    (hu0 : H u0 u0 = 1) (hu1 : H u1 u1 = 1)
    (hv0 : H v0 v0 = 1) (hv1 : H v1 v1 = 1)
    (hδ_le : δ * δ ≤ 1)
    (hfloor0 : δ * δ ≤ (omega u0 (J v0)) * (omega u0 (J v0)))
    (hfloor1 : δ * δ ≤ (omega u0 (J v1)) * (omega u0 (J v1))) :
    bornWeightedOneThird u0 u1 v0 v1 ≤ (8 / 3 : Rat) - ((δ * δ) * (δ * δ)) / 6 := by
  have he0 := eta_le_one_sub_half_delta_sq u0 v0 δ hu0 hv0 hδ_le hfloor0
  have he1 := eta_le_one_sub_half_delta_sq u0 v1 δ hu0 hv1 hδ_le hfloor1
  have hdiv2 : ((δ * δ) / 2) * 2 = δ * δ := by
    change ((δ * δ) * (2 : Rat)⁻¹) * 2 = δ * δ
    have : (2 : Rat) * (2 : Rat)⁻¹ = 1 := Rat.mul_inv_cancel 2 (by decide)
    grind
  let X := 2 - eta u0 v1 - eta u0 v0
  have hsum : δ * δ ≤ X := by dsimp [X]; grind
  have hd2_nonneg : (0 : Rat) ≤ δ * δ := mul_self_nonneg δ
  have hX_nonneg : (0 : Rat) ≤ X := by grind
  have hsq : (δ * δ) * (δ * δ) ≤ X * X := by
    have h1 : (0 : Rat) ≤ X - δ * δ := by grind
    have h2 : (0 : Rat) ≤ X + δ * δ := by grind
    have hp : (0 : Rat) ≤ (X - δ * δ) * (X + δ * δ) := Rat.mul_nonneg h1 h2
    have hid : (X - δ * δ) * (X + δ * δ) = X * X - (δ * δ) * (δ * δ) := by grind
    grind
  have hgap := born_weighted_one_third_gap u0 u1 v0 v1 hu0 hu1 hv0 hv1
  dsimp [X] at hsq
  have hdiv6 : (((δ * δ) * (δ * δ)) / 6) * 6 = (δ * δ) * (δ * δ) := by
    change (((δ * δ) * (δ * δ)) * (6 : Rat)⁻¹) * 6 = (δ * δ) * (δ * δ)
    have : (6 : Rat) * (6 : Rat)⁻¹ = 1 := Rat.mul_inv_cancel 6 (by decide)
    grind
  grind

def u0_w : BornVec := ⟨(1, 0), (0, 0)⟩
def u1_w : BornVec := ⟨(0, 1), (0, 0)⟩
def v0_w : BornVec := ⟨(3 / 5, 0), (4 / 5, 0)⟩
def v1_w : BornVec := ⟨(-(3 / 5), 0), (4 / 5, 0)⟩

/-- Explicit non-vacuity witness for `born_symplectic_floor_raises_threshold` at `δ = 3/5`. -/
theorem born_symplectic_floor_non_vacuous :
    ∃ (u0 u1 v0 v1 : BornVec) (δ : Rat),
      (0 : Rat) < δ ∧
      H u0 u0 = 1 ∧ H u1 u1 = 1 ∧ H v0 v0 = 1 ∧ H v1 v1 = 1 ∧
      δ * δ ≤ 1 ∧
      δ * δ ≤ (omega u0 (J v0)) * (omega u0 (J v0)) ∧
      δ * δ ≤ (omega u0 (J v1)) * (omega u0 (J v1)) ∧
      bornWeightedOneThird u0 u1 v0 v1 ≤ (8 / 3 : Rat) - ((δ * δ) * (δ * δ)) / 6 := by
  have hd_pos : (0 : Rat) < (3 / 5 : Rat) := by grind
  have hu0 : H u0_w u0_w = 1 := by simp only [H, u0_w, dot2]; grind
  have hu1 : H u1_w u1_w = 1 := by simp only [H, u1_w, dot2]; grind
  have hv0 : H v0_w v0_w = 1 := by simp only [H, v0_w, dot2]; grind
  have hv1 : H v1_w v1_w = 1 := by simp only [H, v1_w, dot2]; grind
  have hd_le : (3 / 5 : Rat) * (3 / 5 : Rat) ≤ 1 := by
    have : (25 : Rat) * ((3 / 5 : Rat) * (3 / 5 : Rat)) = 9 := by grind
    grind
  have hf0 : (3 / 5 : Rat) * (3 / 5 : Rat) ≤ (omega u0_w (J v0_w)) * (omega u0_w (J v0_w)) := by
    simp only [omega, J, u0_w, v0_w, dot2]; grind
  have hf1 : (3 / 5 : Rat) * (3 / 5 : Rat) ≤ (omega u0_w (J v1_w)) * (omega u0_w (J v1_w)) := by
    simp only [omega, J, u0_w, v1_w, dot2]; grind
  refine ⟨u0_w, u1_w, v0_w, v1_w, (3 / 5 : Rat), hd_pos, hu0, hu1, hv0, hv1, hd_le, hf0, hf1, ?_⟩
  exact born_symplectic_floor_raises_threshold u0_w u1_w v0_w v1_w (3 / 5 : Rat)
    hu0 hu1 hv0 hv1 hd_le hf0 hf1

/-! ## Part 6 : General Weighted 4-Cycle — Sufficiency & Constructive Necessity -/

def weightedCycleOf (w1 w2 w3 w4 : Rat) (u0 u1 v0 v1 : BornVec) : Rat :=
  w1 * eta u0 v0 + w2 * eta u0 v1 + w3 * eta u1 v0 - w4 * eta u1 v1

/-- Division-free scalar weighted three-step Cauchy-Schwarz identity. -/
theorem weighted_three_step_scalar (w1 w2 w3 x1 x2 x3 : Rat)
    (hw1 : 0 ≤ w1) (hw2 : 0 ≤ w2) (hw3 : 0 ≤ w3) :
    w1 * w2 * w3 * ((x1 + x2 + x3) * (x1 + x2 + x3)) ≤
      (w2 * w3 + w1 * w3 + w1 * w2) * (w1 * (x1 * x1) + w2 * (x2 * x2) + w3 * (x3 * x3)) := by
  let d12 := w1 * x1 - w2 * x2
  let d23 := w2 * x2 - w3 * x3
  let d31 := w3 * x3 - w1 * x1
  have hid :
      (w2 * w3 + w1 * w3 + w1 * w2) * (w1 * (x1 * x1) + w2 * (x2 * x2) + w3 * (x3 * x3)) -
        w1 * w2 * w3 * ((x1 + x2 + x3) * (x1 + x2 + x3)) =
        w3 * (d12 * d12) + w1 * (d23 * d23) + w2 * (d31 * d31) := by
    dsimp [d12, d23, d31]; grind
  have h1 : (0 : Rat) ≤ w3 * (d12 * d12) := Rat.mul_nonneg hw3 (mul_self_nonneg d12)
  have h2 : (0 : Rat) ≤ w1 * (d23 * d23) := Rat.mul_nonneg hw1 (mul_self_nonneg d23)
  have h3 : (0 : Rat) ≤ w2 * (d31 * d31) := Rat.mul_nonneg hw2 (mul_self_nonneg d31)
  grind

/-- 4D vector version of `weighted_three_step_scalar` for `BornVec`. -/
theorem weighted_three_step_born (w1 w2 w3 : Rat) (a b c d : BornVec)
    (hw1 : 0 ≤ w1) (hw2 : 0 ≤ w2) (hw3 : 0 ≤ w3) :
    w1 * w2 * w3 * H (sub a d) (sub a d) ≤
      (w2 * w3 + w1 * w3 + w1 * w2) *
        (w1 * H (sub b c) (sub b c) + w2 * H (sub a b) (sub a b) + w3 * H (sub c d) (sub c d)) := by
  have hx1 := weighted_three_step_scalar w1 w2 w3 (b.x.1 - c.x.1) (a.x.1 - b.x.1) (c.x.1 - d.x.1) hw1 hw2 hw3
  have hx2 := weighted_three_step_scalar w1 w2 w3 (b.x.2 - c.x.2) (a.x.2 - b.x.2) (c.x.2 - d.x.2) hw1 hw2 hw3
  have hxt1 := weighted_three_step_scalar w1 w2 w3 (b.xt.1 - c.xt.1) (a.xt.1 - b.xt.1) (c.xt.1 - d.xt.1) hw1 hw2 hw3
  have hxt2 := weighted_three_step_scalar w1 w2 w3 (b.xt.2 - c.xt.2) (a.xt.2 - b.xt.2) (c.xt.2 - d.xt.2) hw1 hw2 hw3
  have ha1 : (b.x.1 - c.x.1) + (a.x.1 - b.x.1) + (c.x.1 - d.x.1) = a.x.1 - d.x.1 := by grind
  have ha2 : (b.x.2 - c.x.2) + (a.x.2 - b.x.2) + (c.x.2 - d.x.2) = a.x.2 - d.x.2 := by grind
  have hat1 : (b.xt.1 - c.xt.1) + (a.xt.1 - b.xt.1) + (c.xt.1 - d.xt.1) = a.xt.1 - d.xt.1 := by grind
  have hat2 : (b.xt.2 - c.xt.2) + (a.xt.2 - b.xt.2) + (c.xt.2 - d.xt.2) = a.xt.2 - d.xt.2 := by grind
  rw [ha1] at hx1
  rw [ha2] at hx2
  rw [hat1] at hxt1
  rw [hat2] at hxt2
  simp only [H, sub, dot2]
  grind

/-- Helper: if `0 < p` and `p * x ≤ p * y` then `x ≤ y`. -/
theorem le_of_mul_le_mul_pos_left {p x y : Rat} (hp : 0 < p) (h : p * x ≤ p * y) : x ≤ y := by
  have hp_inv : 0 < p⁻¹ := inv_pos_of_pos hp
  have hp_ne : p ≠ 0 := ne_zero_of_pos hp
  have hdiff : (0 : Rat) ≤ p * (y - x) := by grind
  have hm : (0 : Rat) ≤ p⁻¹ * (p * (y - x)) := mul_nonneg_of_pos_of_nonneg hp_inv hdiff
  have hcancel : p⁻¹ * (p * (y - x)) = (p * p⁻¹) * (y - x) := by grind
  rw [hcancel, Rat.mul_inv_cancel p hp_ne] at hm
  grind

/-- Helper: if `0 < p` and `x ≤ y` then `p * x ≤ p * y`. -/
theorem mul_le_mul_of_pos_left {p x y : Rat} (hp : 0 < p) (h : x ≤ y) : p * x ≤ p * y := by
  have hdiff : (0 : Rat) ≤ y - x := by grind
  have hm : (0 : Rat) ≤ p * (y - x) := mul_nonneg_of_pos_of_nonneg hp hdiff
  grind

/-- Helper: if `0 < p` and `x < y` then `p * x < p * y`. -/
theorem mul_lt_mul_of_pos_left {p x y : Rat} (hp : 0 < p) (h : x < y) : p * x < p * y := by
  have hle : p * x ≤ p * y := mul_le_mul_of_pos_left hp (by grind)
  have hne : p * x ≠ p * y := by
    intro heq
    have hp_ne : p ≠ 0 := ne_zero_of_pos hp
    have h0 : p * (y - x) = 0 := by grind
    rcases Rat.mul_eq_zero.mp h0 with h1 | h2
    · exact hp_ne h1
    · grind
  grind

/-- **Sufficiency (`vectors_le_signs_rat`)**: When `1/w₁ + 1/w₂ + 1/w₃ ≤ 1/w₄`,
    no `H`-unit vector configuration in `ℚ² × ℚ²` exceeds the classical sign bound `w₁ + w₂ + w₃ - w₄`. -/
theorem vectors_le_signs_rat (w1 w2 w3 w4 : Rat)
    (hw1 : 0 < w1) (hw2 : 0 < w2) (hw3 : 0 < w3) (hw4 : 0 < w4)
    (hser : w1⁻¹ + w2⁻¹ + w3⁻¹ ≤ w4⁻¹)
    (u0 u1 v0 v1 : BornVec)
    (hu0 : H u0 u0 = 1) (hu1 : H u1 u1 = 1)
    (hv0 : H v0 v0 = 1) (hv1 : H v1 v1 = 1) :
    weightedCycleOf w1 w2 w3 w4 u0 u1 v0 v1 ≤ w1 + w2 + w3 - w4 := by
  let a := J v1
  let b := u0
  let c := J v0
  let d := u1
  have ha : H a a = 1 := by dsimp [a]; rw [H_J_invariant]; exact hv1
  have hc : H c c = 1 := by dsimp [c]; rw [H_J_invariant]; exact hv0
  have hw12 : 0 < w1 * w2 := by
    have := mul_lt_mul_of_pos_left hw1 hw2; grind
  have hw123 : 0 < w1 * w2 * w3 := by
    have := mul_lt_mul_of_pos_left hw12 hw3; grind
  have hw1234 : 0 < w1 * w2 * w3 * w4 := by
    have := mul_lt_mul_of_pos_left hw123 hw4; grind
  have hc1 : w1 * w1⁻¹ = 1 := Rat.mul_inv_cancel w1 (ne_zero_of_pos hw1)
  have hc2 : w2 * w2⁻¹ = 1 := Rat.mul_inv_cancel w2 (ne_zero_of_pos hw2)
  have hc3 : w3 * w3⁻¹ = 1 := Rat.mul_inv_cancel w3 (ne_zero_of_pos hw3)
  have hc4 : w4 * w4⁻¹ = 1 := Rat.mul_inv_cancel w4 (ne_zero_of_pos hw4)
  -- Clear denominators in `w1⁻¹ + w2⁻¹ + w3⁻¹ ≤ w4⁻¹`:
  have hclear : w4 * (w2 * w3 + w1 * w3 + w1 * w2) ≤ w1 * w2 * w3 := by
    have hm := mul_le_mul_of_pos_left hw1234 hser
    have lhs_eq : (w1 * w2 * w3 * w4) * (w1⁻¹ + w2⁻¹ + w3⁻¹) =
        w4 * ((w1 * w1⁻¹) * (w2 * w3) + (w2 * w2⁻¹) * (w1 * w3) + (w3 * w3⁻¹) * (w1 * w2)) := by grind
    have rhs_eq : (w1 * w2 * w3 * w4) * w4⁻¹ = (w1 * w2 * w3) * (w4 * w4⁻¹) := by grind
    rw [lhs_eq, rhs_eq, hc1, hc2, hc3, hc4] at hm
    grind
  let Epos := w1 * H (sub b c) (sub b c) + w2 * H (sub a b) (sub a b) + w3 * H (sub c d) (sub c d)
  have hEpos_nonneg : (0 : Rat) ≤ Epos := by
    dsimp [Epos]
    have p1 := mul_nonneg_of_pos_of_nonneg hw1 (H_self_nonneg (sub b c))
    have p2 := mul_nonneg_of_pos_of_nonneg hw2 (H_self_nonneg (sub a b))
    have p3 := mul_nonneg_of_pos_of_nonneg hw3 (H_self_nonneg (sub c d))
    grind
  have hstep := weighted_three_step_born w1 w2 w3 a b c d (by grind) (by grind) (by grind)
  change w1 * w2 * w3 * H (sub a d) (sub a d) ≤ (w2 * w3 + w1 * w3 + w1 * w2) * Epos at hstep
  have hstep4 := mul_le_mul_of_pos_left hw4 hstep
  have hupper : w4 * ((w2 * w3 + w1 * w3 + w1 * w2) * Epos) ≤ (w1 * w2 * w3) * Epos := by
    have hdiff : (0 : Rat) ≤ (w1 * w2 * w3 - w4 * (w2 * w3 + w1 * w3 + w1 * w2)) * Epos :=
      Rat.mul_nonneg (by grind) hEpos_nonneg
    grind
  have hchain : (w1 * w2 * w3) * (w4 * H (sub a d) (sub a d)) ≤ (w1 * w2 * w3) * Epos := by
    grind
  have hmain : w4 * H (sub a d) (sub a d) ≤ Epos :=
    le_of_mul_le_mul_pos_left hw123 hchain
  have hnorm : ∀ x y : BornVec, H (sub x y) (sub x y) = H x x - 2 * H x y + H y y := by
    intro x y; simp only [H, sub, dot2]; grind
  have hgap :
      2 * ((w1 + w2 + w3 - w4) - weightedCycleOf w1 w2 w3 w4 u0 u1 v0 v1) =
        Epos - w4 * H (sub a d) (sub a d) := by
    dsimp [Epos]
    rw [hnorm b c, hnorm a b, hnorm c d, hnorm a d, ha, hu0, hc, hu1]
    simp only [weightedCycleOf, eta_eq_H_J, a, b, c, d]
    rw [H_symm (J v1) u0, H_symm (J v0) u1, H_symm (J v1) u1]
    grind
  grind

/-- Helper: if `0 < p` and `p * x < p * y` then `x < y`. -/
theorem lt_of_mul_lt_mul_pos_left {p x y : Rat} (hp : 0 < p) (h : p * x < p * y) : x < y := by
  rcases Rat.le_total (a := y) (b := x) with hle | hge
  · have hm := mul_le_mul_of_pos_left hp hle
    grind
  · have hne : x ≠ y := by
      intro heq
      subst heq
      grind
    grind

/-- Corollary (`one_third_rat`): at weights `(1, 1, 1, 1/3)`, `S_(1,1,1,1/3) ≤ 8/3`. -/
theorem one_third_rat (u0 u1 v0 v1 : BornVec)
    (hu0 : H u0 u0 = 1) (hu1 : H u1 u1 = 1)
    (hv0 : H v0 v0 = 1) (hv1 : H v1 v1 = 1) :
    bornWeightedOneThird u0 u1 v0 v1 ≤ 8 / 3 := by
  have hw4_pos : (0 : Rat) < (1 / 3 : Rat) := by grind
  have hser : (1 : Rat)⁻¹ + (1 : Rat)⁻¹ + (1 : Rat)⁻¹ ≤ (1 / 3 : Rat)⁻¹ := by grind
  have h := vectors_le_signs_rat 1 1 1 (1 / 3)
    (by grind) (by grind) (by grind) hw4_pos hser
    u0 u1 v0 v1 hu0 hu1 hv0 hv1
  simp only [weightedCycleOf] at h
  unfold bornWeightedOneThird
  grind

/-! ### Constructive Necessity via Stereographic Unit-Circle Rotations -/

def cmul (p q : Rat × Rat) : Rat × Rat :=
  (p.1 * q.1 - p.2 * q.2, p.1 * q.2 + p.2 * q.1)

theorem norm2_cmul (p q : Rat × Rat) : norm2 (cmul p q) = norm2 p * norm2 q := by
  simp only [norm2, dot2, cmul]; grind

theorem dot2_cmul_right (p z : Rat × Rat) : dot2 p (cmul p z) = norm2 p * z.1 := by
  simp only [norm2, dot2, cmul]; grind

def stereo (t : Rat) : Rat × Rat :=
  ((1 - t * t) / (1 + t * t), (2 * t) / (1 + t * t))

theorem one_add_sq_pos (t : Rat) : (0 : Rat) < 1 + t * t := by
  have := mul_self_nonneg t; grind

theorem norm2_stereo (t : Rat) : norm2 (stereo t) = 1 := by
  have hpos := one_add_sq_pos t
  have hne : 1 + t * t ≠ 0 := ne_zero_of_pos hpos
  simp only [norm2, dot2, stereo]
  have ha : ((1 - t * t) / (1 + t * t)) * (1 + t * t) = 1 - t * t := by
    change ((1 - t * t) * (1 + t * t)⁻¹) * (1 + t * t) = 1 - t * t
    have := Rat.mul_inv_cancel (1 + t * t) hne; grind
  have hb : ((2 * t) / (1 + t * t)) * (1 + t * t) = 2 * t := by
    change ((2 * t) * (1 + t * t)⁻¹) * (1 + t * t) = 2 * t
    have := Rat.mul_inv_cancel (1 + t * t) hne; grind
  have hmul :
      (((1 - t * t) / (1 + t * t)) * ((1 - t * t) / (1 + t * t)) +
       ((2 * t) / (1 + t * t)) * ((2 * t) / (1 + t * t))) *
        ((1 + t * t) * (1 + t * t)) = (1 + t * t) * (1 + t * t) := by grind
  have hpos2 : 0 < (1 + t * t) * (1 + t * t) := by
    have := mul_lt_mul_of_pos_left hpos hpos
    grind
  have hne2 : (1 + t * t) * (1 + t * t) ≠ 0 := ne_zero_of_pos hpos2
  have hzero :
      (((1 - t * t) / (1 + t * t)) * ((1 - t * t) / (1 + t * t)) +
       ((2 * t) / (1 + t * t)) * ((2 * t) / (1 + t * t)) - 1) *
        ((1 + t * t) * (1 + t * t)) = 0 := by grind
  rcases Rat.mul_eq_zero.mp hzero with h1 | h2
  · grind
  · exact absurd h2 hne2

theorem one_sub_stereo_fst (t : Rat) :
    (1 - (stereo t).1) * (1 + t * t) = 2 * (t * t) := by
  have hne : 1 + t * t ≠ 0 := ne_zero_of_pos (one_add_sq_pos t)
  simp only [stereo]
  have ha : ((1 - t * t) / (1 + t * t)) * (1 + t * t) = 1 - t * t := by
    change ((1 - t * t) * (1 + t * t)⁻¹) * (1 + t * t) = 1 - t * t
    have := Rat.mul_inv_cancel (1 + t * t) hne; grind
  grind

theorem one_sub_stereo_fst_le (t : Rat) : 1 - (stereo t).1 ≤ 2 * (t * t) := by
  have hpos := one_add_sq_pos t
  have ht2 : (0 : Rat) ≤ t * t := mul_self_nonneg t
  have hid := one_sub_stereo_fst t
  have hrhs : 2 * (t * t) ≤ (2 * (t * t)) * (1 + t * t) := by
    have h4 : (0 : Rat) ≤ (2 * (t * t)) * (t * t) := Rat.mul_nonneg (by grind) ht2
    grind
  have hdiv : (1 + t * t) * (1 - (stereo t).1) ≤ (1 + t * t) * (2 * (t * t)) := by grind
  exact le_of_mul_le_mul_pos_left hpos hdiv

theorem three_stereo_deficit (t1 t2 t3 : Rat) :
    (1 + t1 * t1) * (1 + t2 * t2) * (1 + t3 * t3) *
      (1 - (cmul (cmul (stereo t2) (stereo t1)) (stereo t3)).1) =
    2 * ((t1 + t2 + t3 - t1 * t2 * t3) * (t1 + t2 + t3 - t1 * t2 * t3)) := by
  have h1 : 1 + t1 * t1 ≠ 0 := ne_zero_of_pos (one_add_sq_pos t1)
  have h2 : 1 + t2 * t2 ≠ 0 := ne_zero_of_pos (one_add_sq_pos t2)
  have h3 : 1 + t3 * t3 ≠ 0 := ne_zero_of_pos (one_add_sq_pos t3)
  have a1 : ((1 - t1 * t1) / (1 + t1 * t1)) * (1 + t1 * t1) = 1 - t1 * t1 := by
    change ((1 - t1 * t1) * (1 + t1 * t1)⁻¹) * (1 + t1 * t1) = 1 - t1 * t1
    have := Rat.mul_inv_cancel (1 + t1 * t1) h1; grind
  have b1 : ((2 * t1) / (1 + t1 * t1)) * (1 + t1 * t1) = 2 * t1 := by
    change ((2 * t1) * (1 + t1 * t1)⁻¹) * (1 + t1 * t1) = 2 * t1
    have := Rat.mul_inv_cancel (1 + t1 * t1) h1; grind
  have a2 : ((1 - t2 * t2) / (1 + t2 * t2)) * (1 + t2 * t2) = 1 - t2 * t2 := by
    change ((1 - t2 * t2) * (1 + t2 * t2)⁻¹) * (1 + t2 * t2) = 1 - t2 * t2
    have := Rat.mul_inv_cancel (1 + t2 * t2) h2; grind
  have b2 : ((2 * t2) / (1 + t2 * t2)) * (1 + t2 * t2) = 2 * t2 := by
    change ((2 * t2) * (1 + t2 * t2)⁻¹) * (1 + t2 * t2) = 2 * t2
    have := Rat.mul_inv_cancel (1 + t2 * t2) h2; grind
  have a3 : ((1 - t3 * t3) / (1 + t3 * t3)) * (1 + t3 * t3) = 1 - t3 * t3 := by
    change ((1 - t3 * t3) * (1 + t3 * t3)⁻¹) * (1 + t3 * t3) = 1 - t3 * t3
    have := Rat.mul_inv_cancel (1 + t3 * t3) h3; grind
  have b3 : ((2 * t3) / (1 + t3 * t3)) * (1 + t3 * t3) = 2 * t3 := by
    change ((2 * t3) * (1 + t3 * t3)⁻¹) * (1 + t3 * t3) = 2 * t3
    have := Rat.mul_inv_cancel (1 + t3 * t3) h3; grind
  simp only [cmul, stereo]
  grind

theorem prod_three_one_add_le {a b c : Rat}
    (ha0 : 0 ≤ a) (hb0 : 0 ≤ b) (hc0 : 0 ≤ c)
    (ha1 : a ≤ 1) (hb1 : b ≤ 1) (hc1 : c ≤ 1) :
    (1 + a) * (1 + b) * (1 + c) ≤ 1 + 4 * (a + b + c) := by
  have hab : a * b ≤ a := by
    have := Rat.mul_nonneg ha0 (by grind : 0 ≤ 1 - b); grind
  have hbc : b * c ≤ b := by
    have := Rat.mul_nonneg hb0 (by grind : 0 ≤ 1 - c); grind
  have hca : c * a ≤ c := by
    have := Rat.mul_nonneg hc0 (by grind : 0 ≤ 1 - a); grind
  have habc : a * b * c ≤ a := by
    have hab0 : 0 ≤ a * b := Rat.mul_nonneg ha0 hb0
    have h1 : a * b * c ≤ a * b := by
      have := Rat.mul_nonneg hab0 (by grind : 0 ≤ 1 - c); grind
    grind
  grind

theorem exists_small_eps (γ M w4 P : Rat)
    (hγ : 0 < γ) (hM : 0 < M) (hw4 : 0 < w4) (hP : 0 < P) :
    ∃ ε : Rat,
      0 < ε ∧
      0 < ε * ε ∧
      4 * ((ε * ε) * M) < 1 ∧
      (ε * ε) * (4 * M + 2 * w4 * P) < γ := by
  have hwP : 0 < w4 * P := by have := mul_lt_mul_of_pos_left hw4 hP; grind
  let K := 1 + 4 * M + 2 * w4 * P
  have hK_gt1 : 1 < K := by dsimp [K]; grind
  have hK_pos : 0 < K := by grind
  have h1γ_pos : 0 < 1 + γ := by grind
  let den := (1 + γ) * K
  have hden_gt : γ < den := by
    have := mul_lt_mul_of_pos_left h1γ_pos hK_gt1
    dsimp [den]; grind
  have hden_pos : 0 < den := by grind
  let ε := γ * den⁻¹
  have hε_pos : 0 < ε := by
    have hinv : 0 < den⁻¹ := inv_pos_of_pos hden_pos
    have h := mul_lt_mul_of_pos_left hγ hinv
    dsimp [ε]; grind
  have hden_mul : den * ε = γ := by
    have hc : den * den⁻¹ = 1 := Rat.mul_inv_cancel den (ne_zero_of_pos hden_pos)
    dsimp [ε]; grind
  have hε_lt1 : ε < 1 := by
    apply lt_of_mul_lt_mul_pos_left hden_pos
    grind
  have he2_pos : 0 < ε * ε := by
    have := mul_lt_mul_of_pos_left hε_pos hε_pos; grind
  have he2_lt_ε : ε * ε < ε := by
    have := mul_lt_mul_of_pos_left hε_pos hε_lt1; grind
  have h1gK : (1 + γ) * (ε * K) = γ := by
    have : (1 + γ) * (ε * K) = den * ε := by dsimp [den]; grind
    rw [this, hden_mul]
  have hεK_lt1 : ε * K < 1 := by
    apply lt_of_mul_lt_mul_pos_left h1γ_pos
    grind
  have hεK_ltγ : ε * K < γ := by
    apply lt_of_mul_lt_mul_pos_left h1γ_pos
    have hγ2 : 0 < γ * γ := by have := mul_lt_mul_of_pos_left hγ hγ; grind
    grind
  have he2K_lt_εK : (ε * ε) * K < ε * K := by
    have h := mul_lt_mul_of_pos_left hK_pos he2_lt_ε
    grind
  have he2K_lt1 : (ε * ε) * K < 1 := by grind
  have he2K_ltγ : (ε * ε) * K < γ := by grind
  have hexp : (ε * ε) * K = (ε * ε) + 4 * ((ε * ε) * M) + (ε * ε) * (2 * w4 * P) := by
    dsimp [K]; grind
  have he2_wP : 0 < (ε * ε) * (2 * w4 * P) := by
    have h2 : 0 < 2 * w4 * P := by grind
    have := mul_lt_mul_of_pos_left he2_pos h2
    grind
  refine ⟨ε, hε_pos, he2_pos, ?_, ?_⟩
  · grind
  · have : (ε * ε) * K = (ε * ε) + (ε * ε) * (4 * M + 2 * w4 * P) := by dsimp [K]; grind
    grind

theorem stereo_witness_exceeds (w1 w2 w3 w4 ε : Rat)
    (hw1 : 0 < w1) (hw2 : 0 < w2) (hw3 : 0 < w3) (hw4 : 0 < w4)
    (he2_pos : 0 < ε * ε)
    (hM_bound : 4 * ((ε * ε) * (w1⁻¹ * w1⁻¹ + w2⁻¹ * w2⁻¹ + w3⁻¹ * w3⁻¹)) < 1)
    (hγ_bound : (ε * ε) * (4 * (w1⁻¹ * w1⁻¹ + w2⁻¹ * w2⁻¹ + w3⁻¹ * w3⁻¹) +
                  2 * w4 * (w1⁻¹ * w2⁻¹ * w3⁻¹)) <
                w4 * (w1⁻¹ + w2⁻¹ + w3⁻¹) - 1) :
    ∃ (u0 u1 v0 v1 : BornVec),
      H u0 u0 = 1 ∧ H u1 u1 = 1 ∧ H v0 v0 = 1 ∧ H v1 v1 = 1 ∧
      w1 + w2 + w3 - w4 < weightedCycleOf w1 w2 w3 w4 u0 u1 v0 v1 := by
  have hR_pos : 0 < w1⁻¹ + w2⁻¹ + w3⁻¹ := by
    have h1 := inv_pos_of_pos hw1
    have h2 := inv_pos_of_pos hw2
    have h3 := inv_pos_of_pos hw3
    grind
  let t1 := ε * w1⁻¹
  let t2 := ε * w2⁻¹
  let t3 := ε * w3⁻¹
  let pa : Rat × Rat := (1, 0)
  let pb : Rat × Rat := stereo t2
  let pc : Rat × Rat := cmul pb (stereo t1)
  let pd : Rat × Rat := cmul pc (stereo t3)
  let u0 : BornVec := ⟨pb, (0, 0)⟩
  let u1 : BornVec := ⟨pd, (0, 0)⟩
  let v0 : BornVec := ⟨(0, 0), pc⟩
  let v1 : BornVec := ⟨(0, 0), pa⟩
  have hpb_norm : norm2 pb = 1 := norm2_stereo t2
  have hpc_norm : norm2 pc = 1 := by
    dsimp [pc]; rw [norm2_cmul, hpb_norm, norm2_stereo]; grind
  have hpd_norm : norm2 pd = 1 := by
    dsimp [pd]; rw [norm2_cmul, hpc_norm, norm2_stereo]; grind
  have hu0 : H u0 u0 = 1 := by
    have := hpb_norm; simp only [H, u0, norm2, dot2] at this ⊢; grind
  have hu1 : H u1 u1 = 1 := by
    have := hpd_norm; simp only [H, u1, norm2, dot2] at this ⊢; grind
  have hv0 : H v0 v0 = 1 := by
    have := hpc_norm; simp only [H, v0, norm2, dot2] at this ⊢; grind
  have hv1 : H v1 v1 = 1 := by simp only [H, v1, pa, dot2]; grind
  refine ⟨u0, u1, v0, v1, hu0, hu1, hv0, hv1, ?_⟩
  have heta1 : eta u0 v0 = (stereo t1).1 := by
    have hd := dot2_cmul_right pb (stereo t1)
    rw [hpb_norm] at hd
    simp only [eta, u0, v0, pc, dot2] at hd ⊢; grind
  have heta2 : eta u0 v1 = (stereo t2).1 := by
    simp only [eta, u0, v1, pb, pa, dot2]; grind
  have heta3 : eta u1 v0 = (stereo t3).1 := by
    have hd := dot2_cmul_right pc (stereo t3)
    rw [hpc_norm] at hd
    simp only [eta, u1, v0, pd, dot2] at hd ⊢; grind
  have heta4 : eta u1 v1 = pd.1 := by
    simp only [eta, u1, v1, pa, dot2]; grind
  have hl1 : w1 * (1 - eta u0 v0) ≤ 2 * (w1 * (t1 * t1)) := by
    rw [heta1]; have := mul_le_mul_of_pos_left hw1 (one_sub_stereo_fst_le t1); grind
  have hl2 : w2 * (1 - eta u0 v1) ≤ 2 * (w2 * (t2 * t2)) := by
    rw [heta2]; have := mul_le_mul_of_pos_left hw2 (one_sub_stereo_fst_le t2); grind
  have hl3 : w3 * (1 - eta u1 v0) ≤ 2 * (w3 * (t3 * t3)) := by
    rw [heta3]; have := mul_le_mul_of_pos_left hw3 (one_sub_stereo_fst_le t3); grind
  have hc1 : w1 * w1⁻¹ = 1 := Rat.mul_inv_cancel w1 (ne_zero_of_pos hw1)
  have hc2 : w2 * w2⁻¹ = 1 := Rat.mul_inv_cancel w2 (ne_zero_of_pos hw2)
  have hc3 : w3 * w3⁻¹ = 1 := Rat.mul_inv_cancel w3 (ne_zero_of_pos hw3)
  have hsum_t :
      w1 * (t1 * t1) + w2 * (t2 * t2) + w3 * (t3 * t3) =
        (ε * ε) * (w1⁻¹ + w2⁻¹ + w3⁻¹) := by
    dsimp [t1, t2, t3]
    have a1 : w1 * ((ε * w1⁻¹) * (ε * w1⁻¹)) = (ε * ε) * ((w1 * w1⁻¹) * w1⁻¹) := by grind
    have a2 : w2 * ((ε * w2⁻¹) * (ε * w2⁻¹)) = (ε * ε) * ((w2 * w2⁻¹) * w2⁻¹) := by grind
    have a3 : w3 * ((ε * w3⁻¹) * (ε * w3⁻¹)) = (ε * ε) * ((w3 * w3⁻¹) * w3⁻¹) := by grind
    rw [a1, a2, a3, hc1, hc2, hc3]; grind
  have ht_sum :
      t1 * t1 + t2 * t2 + t3 * t3 =
        (ε * ε) * (w1⁻¹ * w1⁻¹ + w2⁻¹ * w2⁻¹ + w3⁻¹ * w3⁻¹) := by
    dsimp [t1, t2, t3]; grind
  have ht1_nn := mul_self_nonneg t1
  have ht2_nn := mul_self_nonneg t2
  have ht3_nn := mul_self_nonneg t3
  have ht1_le1 : t1 * t1 ≤ 1 := by grind
  have ht2_le1 : t2 * t2 ≤ 1 := by grind
  have ht3_le1 : t3 * t3 ≤ 1 := by grind
  have hD_pos : 0 < (1 + t1 * t1) * (1 + t2 * t2) * (1 + t3 * t3) := by
    have p1 := one_add_sq_pos t1
    have p2 := one_add_sq_pos t2
    have p3 := one_add_sq_pos t3
    have p12 := mul_lt_mul_of_pos_left p1 p2
    have p123 := mul_lt_mul_of_pos_left (by grind : 0 < (1 + t1 * t1) * (1 + t2 * t2)) p3
    grind
  have hD_le :
      (1 + t1 * t1) * (1 + t2 * t2) * (1 + t3 * t3) ≤
        1 + 4 * ((ε * ε) * (w1⁻¹ * w1⁻¹ + w2⁻¹ * w2⁻¹ + w3⁻¹ * w3⁻¹)) := by
    have hp := prod_three_one_add_le ht1_nn ht2_nn ht3_nn ht1_le1 ht2_le1 ht3_le1
    rw [ht_sum] at hp; exact hp
  have hdef := three_stereo_deficit t1 t2 t3
  change (1 + t1 * t1) * (1 + t2 * t2) * (1 + t3 * t3) * (1 - pd.1) =
    2 * ((t1 + t2 + t3 - t1 * t2 * t3) * (t1 + t2 + t3 - t1 * t2 * t3)) at hdef
  have hpoly :
      t1 + t2 + t3 - t1 * t2 * t3 =
        ε * ((w1⁻¹ + w2⁻¹ + w3⁻¹) - (ε * ε) * (w1⁻¹ * w2⁻¹ * w3⁻¹)) := by
    dsimp [t1, t2, t3]; grind
  have hdef2 :
      ((1 + t1 * t1) * (1 + t2 * t2) * (1 + t3 * t3)) * (w4 * (1 - eta u1 v1)) =
        (2 * (ε * ε)) *
          (w4 * (((w1⁻¹ + w2⁻¹ + w3⁻¹) - (ε * ε) * (w1⁻¹ * w2⁻¹ * w3⁻¹)) *
                 ((w1⁻¹ + w2⁻¹ + w3⁻¹) - (ε * ε) * (w1⁻¹ * w2⁻¹ * w3⁻¹)))) := by
    rw [heta4]
    have hcomm :
        ((1 + t1 * t1) * (1 + t2 * t2) * (1 + t3 * t3)) * (w4 * (1 - pd.1)) =
          w4 * (((1 + t1 * t1) * (1 + t2 * t2) * (1 + t3 * t3)) * (1 - pd.1)) := by grind
    rw [hcomm, hdef, hpoly]; grind
  have key_lt :
      (w1⁻¹ + w2⁻¹ + w3⁻¹) *
        (1 + 4 * ((ε * ε) * (w1⁻¹ * w1⁻¹ + w2⁻¹ * w2⁻¹ + w3⁻¹ * w3⁻¹))) <
      w4 * (((w1⁻¹ + w2⁻¹ + w3⁻¹) - (ε * ε) * (w1⁻¹ * w2⁻¹ * w3⁻¹)) *
            ((w1⁻¹ + w2⁻¹ + w3⁻¹) - (ε * ε) * (w1⁻¹ * w2⁻¹ * w3⁻¹))) := by
    have hmulR := mul_lt_mul_of_pos_left hR_pos hγ_bound
    have hsqP : (0 : Rat) ≤ w4 * (((ε * ε) * (w1⁻¹ * w2⁻¹ * w3⁻¹)) * ((ε * ε) * (w1⁻¹ * w2⁻¹ * w3⁻¹))) :=
      mul_nonneg_of_pos_of_nonneg hw4 (mul_self_nonneg ((ε * ε) * (w1⁻¹ * w2⁻¹ * w3⁻¹)))
    grind
  have hRD_le := mul_le_mul_of_pos_left hR_pos hD_le
  have hRD_lt :
      (w1⁻¹ + w2⁻¹ + w3⁻¹) * ((1 + t1 * t1) * (1 + t2 * t2) * (1 + t3 * t3)) <
      w4 * (((w1⁻¹ + w2⁻¹ + w3⁻¹) - (ε * ε) * (w1⁻¹ * w2⁻¹ * w3⁻¹)) *
            ((w1⁻¹ + w2⁻¹ + w3⁻¹) - (ε * ε) * (w1⁻¹ * w2⁻¹ * w3⁻¹))) := by grind
  have h2e2 : 0 < 2 * (ε * ε) := by grind
  have hgain_D := mul_lt_mul_of_pos_left h2e2 hRD_lt
  rw [← hdef2] at hgain_D
  have hgain : 2 * ((ε * ε) * (w1⁻¹ + w2⁻¹ + w3⁻¹)) < w4 * (1 - eta u1 v1) := by
    apply lt_of_mul_lt_mul_pos_left hD_pos
    grind
  have hexcess :
      weightedCycleOf w1 w2 w3 w4 u0 u1 v0 v1 - (w1 + w2 + w3 - w4) =
        w4 * (1 - eta u1 v1) -
          (w1 * (1 - eta u0 v0) + w2 * (1 - eta u0 v1) + w3 * (1 - eta u1 v0)) := by
    simp only [weightedCycleOf]; grind
  grind

/-- **Constructive Necessity (`series_resistance_necessity_rat`)**:
    Whenever `w₁, w₂, w₃, w₄ > 0` satisfy `1/w₄ < 1/w₁ + 1/w₂ + 1/w₃`,
    there exist `H`-unit vectors in `ℚ² × ℚ²` strictly exceeding `w₁ + w₂ + w₃ - w₄`. -/
theorem series_resistance_necessity_rat (w1 w2 w3 w4 : Rat)
    (hw1 : 0 < w1) (hw2 : 0 < w2) (hw3 : 0 < w3) (hw4 : 0 < w4)
    (hstrict : w4⁻¹ < w1⁻¹ + w2⁻¹ + w3⁻¹) :
    ∃ (u0 u1 v0 v1 : BornVec),
      H u0 u0 = 1 ∧ H u1 u1 = 1 ∧ H v0 v0 = 1 ∧ H v1 v1 = 1 ∧
      w1 + w2 + w3 - w4 < weightedCycleOf w1 w2 w3 w4 u0 u1 v0 v1 := by
  have hi1 : 0 < w1⁻¹ := inv_pos_of_pos hw1
  have hi2 : 0 < w2⁻¹ := inv_pos_of_pos hw2
  have hi3 : 0 < w3⁻¹ := inv_pos_of_pos hw3
  have hγ : 0 < w4 * (w1⁻¹ + w2⁻¹ + w3⁻¹) - 1 := by
    have hm := mul_lt_mul_of_pos_left hw4 hstrict
    have hc4 : w4 * w4⁻¹ = 1 := Rat.mul_inv_cancel w4 (ne_zero_of_pos hw4)
    grind
  have hM : 0 < w1⁻¹ * w1⁻¹ + w2⁻¹ * w2⁻¹ + w3⁻¹ * w3⁻¹ := by
    have h1 := mul_lt_mul_of_pos_left hi1 hi1
    have h2 := mul_self_nonneg w2⁻¹
    have h3 := mul_self_nonneg w3⁻¹
    grind
  have hP : 0 < w1⁻¹ * w2⁻¹ * w3⁻¹ := by
    have h12 := mul_lt_mul_of_pos_left hi1 hi2
    have h123 := mul_lt_mul_of_pos_left (by grind : 0 < w1⁻¹ * w2⁻¹) hi3
    grind
  rcases exists_small_eps _ _ _ _ hγ hM hw4 hP with ⟨ε, _, he2_pos, hMb, hγb⟩
  exact stereo_witness_exceeds w1 w2 w3 w4 ε hw1 hw2 hw3 hw4 he2_pos hMb hγb

end DualScaleOptDL.FrustratedCycles
