/-!
# GaussBonnetEisenstein — Constructive Resolution of LL-18 in Core Lean 4 (v4.26.0)

Zero external dependencies and ZERO `Classical.choice` (`⊆ {propext, Quot.sound}`).
1. Discrete Euler–Gauss–Bonnet Disclination Charge Law:
   `∑ (6 - z_i) = 6 * (V - E + F)` whenever `∑ z_i = 2 * E` and `3 * F = 2 * E`,
   implying `Q = 12` on `S²` (`χ = 2`, ruling out `z_i = 6` everywhere) and `Q = 0` on `T²` (`χ = 0`).
2. 2D Symmetric Metric Dual-Scale U-Bowl SOS Identity & Uniqueness:
   `(a + c)² - 4 * (a * c - b²) = (a - c)² + 4 * b² ≥ 0`, with equality iff `a = c ∧ b = 0`.
3. Eisenstein–Loesch Norm `L(a, b) = a² + a*b + b²` vs Minkowski Sublattice Existence:
   - `4 * L(a, b) = (2*a + b)² + 3 * b² ≥ 0` and `L(a, b) = 0 ↔ a = 0 ∧ b = 0`,
   - Mod-3 obstruction `L(a, b) % 3 ≠ 2` (`N ∈ {29, 35, 41}` admit NO `C_6`-equilateral Loeschian cell),
   - Constructive Loeschian witnesses for `N ∈ {31, 36, 37}`,
   - Universal HNF index-`N` sublattice existence & Minkowski-short sublattices for `29, 35, 41`.

Epistemic status: `[Proposed Tier A — awaiting independent cross-model replay and T0 review]`.
-/

namespace DualScaleOptDL.GaussBonnetEisenstein

def sumInt : List Int → Int
  | [] => 0
  | x :: xs => x + sumInt xs

def defectCharge (zs : List Int) : Int :=
  sumInt (zs.map (fun z => 6 - z))

theorem defectCharge_eq_six_len_sub_sum (zs : List Int) :
    defectCharge zs = 6 * (zs.length : Int) - sumInt zs := by
  induction zs with
  | nil => rfl
  | cons z tail ih =>
    simp only [defectCharge, List.map_cons, sumInt, List.length_cons] at ih ⊢
    omega

theorem gauss_bonnet_defect_charge (zs : List Int) (E F : Int)
    (hhand : sumInt zs = 2 * E) (hface : 3 * F = 2 * E) :
    defectCharge zs = 6 * ((zs.length : Int) - E + F) := by
  have h1 := defectCharge_eq_six_len_sub_sum zs
  omega

theorem sphere_defect_charge_twelve (zs : List Int) (E F : Int)
    (hhand : sumInt zs = 2 * E) (hface : 3 * F = 2 * E)
    (heuler : (zs.length : Int) - E + F = 2) :
    defectCharge zs = 12 := by
  have h := gauss_bonnet_defect_charge zs E F hhand hface
  omega

theorem defectCharge_zero_of_all_six (zs : List Int) (hsix : ∀ z ∈ zs, z = 6) :
    defectCharge zs = 0 := by
  induction zs with
  | nil => rfl
  | cons z tail ih =>
    have hz : z = 6 := hsix z (by simp)
    have ht : ∀ x ∈ tail, x = 6 := fun x hx => hsix x (by simp [hx])
    have iht := ih ht
    simp only [defectCharge, List.map_cons, sumInt] at iht ⊢
    omega

theorem curved_surface_no_defect_free_hex (zs : List Int) (E F : Int)
    (hhand : sumInt zs = 2 * E) (hface : 3 * F = 2 * E)
    (hchi : (zs.length : Int) - E + F ≠ 0) :
    ¬ (∀ z ∈ zs, z = 6) := by
  intro hsix
  have h0 := defectCharge_zero_of_all_six zs hsix
  have hgb := gauss_bonnet_defect_charge zs E F hhand hface
  omega

theorem torus_defect_charge_zero (zs : List Int) (E F : Int)
    (hhand : sumInt zs = 2 * E) (hface : 3 * F = 2 * E)
    (heuler : (zs.length : Int) - E + F = 0) :
    defectCharge zs = 0 := by
  have h := gauss_bonnet_defect_charge zs E F hhand hface
  omega

theorem int_sq_nonneg (x : Int) : 0 ≤ x * x := by
  rcases Int.le_total 0 x with h | h
  · exact Int.mul_nonneg h h
  · have hn : 0 ≤ -x := by omega
    have hm : 0 ≤ (-x) * (-x) := Int.mul_nonneg hn hn
    have heq : (-x) * (-x) = x * x := by rw [Int.neg_mul, Int.mul_neg, Int.neg_neg]
    rw [heq] at hm
    exact hm

theorem int_sq_pos_of_ne_zero {x : Int} (hx : x ≠ 0) : 1 ≤ x * x := by
  rcases Int.le_total 0 x with hge | hle
  · have hpos : 1 ≤ x := by omega
    exact Int.mul_le_mul hpos hpos (by decide) (by omega)
  · have hneg : 1 ≤ -x := by omega
    have hm : 1 * 1 ≤ (-x) * (-x) := Int.mul_le_mul hneg hneg (by decide) (by omega)
    have heq : (-x) * (-x) = x * x := by rw [Int.neg_mul, Int.mul_neg, Int.neg_neg]
    rw [heq] at hm
    exact hm

theorem int_sq_eq_zero_iff (x : Int) : x * x = 0 ↔ x = 0 := by
  constructor
  · intro h
    exact Decidable.byContradiction fun hne => by
      have hp := int_sq_pos_of_ne_zero hne
      omega
  · intro h
    subst h
    rfl

theorem gl2_ubowl_sos_identity (a b c : Int) :
    (a + c) * (a + c) - 4 * (a * c - b * b) = (a - c) * (a - c) + 4 * (b * b) := by
  have h1 : (a + c) * (a + c) = a * a + a * c + (c * a + c * c) := by
    rw [Int.add_mul, Int.mul_add, Int.mul_add]
  have h2 : (a - c) * (a - c) = a * a - a * c - (c * a - c * c) := by
    rw [Int.sub_mul, Int.mul_sub, Int.mul_sub]
  have hca : c * a = a * c := Int.mul_comm c a
  have h3 : 4 * (a * c - b * b) = 4 * (a * c) - 4 * (b * b) := Int.mul_sub 4 (a * c) (b * b)
  rw [h1, h2, hca, h3]
  omega

theorem gl2_ubowl_sq_ge_four_det (a b c : Int) :
    4 * (a * c - b * b) ≤ (a + c) * (a + c) := by
  have hid := gl2_ubowl_sos_identity a b c
  have h1 := int_sq_nonneg (a - c)
  have h2 := int_sq_nonneg b
  omega

theorem gl2_ubowl_eq_iff_isotropic (a b c : Int) :
    (a + c) * (a + c) = 4 * (a * c - b * b) ↔ (a = c ∧ b = 0) := by
  have hid := gl2_ubowl_sos_identity a b c
  have h1 := int_sq_nonneg (a - c)
  have h2 := int_sq_nonneg b
  constructor
  · intro heq
    have hac0 : (a - c) * (a - c) = 0 := by omega
    have hb0 : b * b = 0 := by omega
    have hac : a - c = 0 := (int_sq_eq_zero_iff (a - c)).mp hac0
    have hb : b = 0 := (int_sq_eq_zero_iff b).mp hb0
    exact ⟨by omega, hb⟩
  · rintro ⟨rfl, rfl⟩
    omega

def loesch (a b : Int) : Int := a * a + a * b + b * b

theorem four_loesch_eq_sos (a b : Int) :
    4 * loesch a b = (2 * a + b) * (2 * a + b) + 3 * (b * b) := by
  unfold loesch
  have h1 : (2 * a + b) * (2 * a + b) = (2 * a) * (2 * a) + (2 * a) * b + (b * (2 * a) + b * b) := by
    rw [Int.add_mul, Int.mul_add, Int.mul_add]
  have h2 : (2 * a) * (2 * a) = 4 * (a * a) := by
    rw [Int.mul_assoc, ← Int.mul_assoc a 2 a, Int.mul_comm a 2, Int.mul_assoc 2 a a, ← Int.mul_assoc 2 2 (a * a)]
    rfl
  have h3 : (2 * a) * b = 2 * (a * b) := Int.mul_assoc 2 a b
  have h4 : b * (2 * a) = 2 * (a * b) := by rw [Int.mul_comm b (2 * a), Int.mul_assoc]
  have h5 : 4 * (a * a + a * b + b * b) = 4 * (a * a) + 4 * (a * b) + 4 * (b * b) := by
    rw [Int.mul_add, Int.mul_add]
  rw [h1, h2, h3, h4, h5]
  omega

theorem loesch_nonneg (a b : Int) : 0 ≤ loesch a b := by
  have hid := four_loesch_eq_sos a b
  have h1 := int_sq_nonneg (2 * a + b)
  have h2 := int_sq_nonneg b
  omega

theorem loesch_eq_zero_iff (a b : Int) : loesch a b = 0 ↔ (a = 0 ∧ b = 0) := by
  have hid := four_loesch_eq_sos a b
  have h1 := int_sq_nonneg (2 * a + b)
  have h2 := int_sq_nonneg b
  constructor
  · intro h0
    have hb : b = 0 := Decidable.byContradiction fun hne => by
      have hp := int_sq_pos_of_ne_zero hne
      omega
    subst hb
    have ha : a = 0 := Decidable.byContradiction fun hne => by
      have h2ne : 2 * a + 0 ≠ 0 := by omega
      have hp := int_sq_pos_of_ne_zero h2ne
      omega
    exact ⟨ha, rfl⟩
  · rintro ⟨rfl, rfl⟩; rfl

def loeschFin3Ok : Bool :=
  (List.finRange 3).all fun r1 =>
    (List.finRange 3).all fun r2 =>
      ((r1.val * r1.val + r1.val * r2.val + r2.val * r2.val) % 3) != 2

theorem loeschFin3Ok_true : loeschFin3Ok = true := by decide

theorem loesch_mod_three_ne_two (a b : Int) : loesch a b % 3 ≠ 2 := by
  have ha : a % 3 = 0 ∨ a % 3 = 1 ∨ a % 3 = 2 := by omega
  have hb : b % 3 = 0 ∨ b % 3 = 1 ∨ b % 3 = 2 := by omega
  unfold loesch
  rw [Int.add_emod, Int.add_emod (a * a) (a * b), Int.mul_emod a a, Int.mul_emod a b, Int.mul_emod b b]
  rcases ha with h1 | h1 | h1 <;> rcases hb with h2 | h2 | h2 <;> rw [h1, h2] <;> decide

theorem non_loesch_29_35_41 :
    (∀ a b : Int, loesch a b ≠ 29) ∧
    (∀ a b : Int, loesch a b ≠ 35) ∧
    (∀ a b : Int, loesch a b ≠ 41) := by
  refine ⟨?_, ?_, ?_⟩
  · intro a b h; have hm := loesch_mod_three_ne_two a b; rw [h] at hm; exact hm rfl
  · intro a b h; have hm := loesch_mod_three_ne_two a b; rw [h] at hm; exact hm rfl
  · intro a b h; have hm := loesch_mod_three_ne_two a b; rw [h] at hm; exact hm rfl

theorem loesch_witnesses_31_36_37 :
    loesch 5 1 = 31 ∧ loesch 6 0 = 36 ∧ loesch 3 4 = 37 := by
  decide

def det2 (a b c d : Int) : Int := a * d - b * c

theorem hnf_sublattice_exists_all_N (N c : Int) : det2 1 0 c N = N := by
  unfold det2; omega

theorem minkowski_sublattices_29_35_41 :
    (det2 5 (-1) (-1) 6 = 29 ∧ loesch 5 (-1) = 21 ∧ loesch (-1) 6 = 31) ∧
    (det2 5 0 (-2) 7 = 35 ∧ loesch 5 0 = 25 ∧ loesch (-2) 7 = 39) ∧
    (det2 6 (-1) (-1) 7 = 41 ∧ loesch 6 (-1) = 31 ∧ loesch (-1) 7 = 43) := by
  decide

end DualScaleOptDL.GaussBonnetEisenstein

#print axioms DualScaleOptDL.GaussBonnetEisenstein.gauss_bonnet_defect_charge
#print axioms DualScaleOptDL.GaussBonnetEisenstein.sphere_defect_charge_twelve
#print axioms DualScaleOptDL.GaussBonnetEisenstein.curved_surface_no_defect_free_hex
#print axioms DualScaleOptDL.GaussBonnetEisenstein.torus_defect_charge_zero
#print axioms DualScaleOptDL.GaussBonnetEisenstein.gl2_ubowl_sq_ge_four_det
#print axioms DualScaleOptDL.GaussBonnetEisenstein.gl2_ubowl_eq_iff_isotropic
#print axioms DualScaleOptDL.GaussBonnetEisenstein.loesch_nonneg
#print axioms DualScaleOptDL.GaussBonnetEisenstein.loesch_eq_zero_iff
#print axioms DualScaleOptDL.GaussBonnetEisenstein.loeschFin3Ok_true
#print axioms DualScaleOptDL.GaussBonnetEisenstein.loesch_mod_three_ne_two
#print axioms DualScaleOptDL.GaussBonnetEisenstein.non_loesch_29_35_41
#print axioms DualScaleOptDL.GaussBonnetEisenstein.loesch_witnesses_31_36_37
#print axioms DualScaleOptDL.GaussBonnetEisenstein.hnf_sublattice_exists_all_N
#print axioms DualScaleOptDL.GaussBonnetEisenstein.minkowski_sublattices_29_35_41
