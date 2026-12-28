/-
# DualScaleOptDL.HodgeFrustration — Discrete Hodge Decomposition, `ℤ₂` Gauge Invariance & Dual Brackets

Core Lean 4 (`v4.26.0`, zero external dependencies) over `Rat`.
Formalizes WP1b & the WP4b dual lower-bound certificate:
1. Finite cellular 2-complexes `K = (Fin nV, Fin nE, Fin nF)` and discrete operators
   `grad`, `div`, `curl`, `curlAdj`, `hodgeLaplacian`.
2. Exact adjoints (`grad_div_adjoint`, `curl_curlAdj_adjoint`), cochain identities
   (`curl_comp_grad_eq_zero`, `div_comp_curlAdj_eq_zero`), `ker(L₁) = H¹(K)`,
   3-sector pairwise orthogonality, and additive gauge invariance of the frustrated sector.
3. **Complete constructive proof of `hodge_decomposition_exists_unique`** (both existence via
   algebraic Gram-Schmidt projection and uniqueness via `normSq_add_of_ortho`).
4. `ℤ₂` gauge invariance of Ising and twisted Dirichlet energies (`isingEnergy_gauge_invariant`,
   `twistedDirichlet_gauge_invariant`, `isBalanced_iff_signField_in_ker_twistedGrad`).
5. Positive control (`triangleK3_afm_frustrated`, `triangleK3_circulation_in_curlAdj`)
   and negative control (`treeP3_always_balanced`, `treeP3_harmonic_trivial`).
6. Anderson plaquette/cycle dual lower-bound certificate (`plaquette_two_sided_bracket`) for WP4b.

Epistemic status: `[Proposed Tier A — awaiting independent replay and T0 review]`.
-/

import DualScaleOptDL.DualScaleTrace

namespace DualScaleOptDL.HodgeFrustration

open DualScaleOptDL.DualScaleTrace

/-! ## Part 1 : Finite Euclidean Vector Space `(Fin n → Rat)` -/

def finSum : {n : Nat} → (Fin n → Rat) → Rat
  | 0, _ => 0
  | n + 1, f => f ⟨0, Nat.zero_lt_succ n⟩ + finSum (fun i : Fin n => f i.succ)

theorem finSum_congr {n : Nat} {f g : Fin n → Rat} (h : ∀ i, f i = g i) :
    finSum f = finSum g := by
  induction n with
  | zero => rfl
  | succ m ih =>
    simp only [finSum, h ⟨0, Nat.zero_lt_succ m⟩]
    rw [ih (fun i => h i.succ)]

theorem finSum_const_zero (n : Nat) : finSum (fun _ : Fin n => (0 : Rat)) = 0 := by
  induction n with
  | zero => rfl
  | succ m ih => simp only [finSum, ih]; grind

theorem finSum_add {n : Nat} (f g : Fin n → Rat) :
    finSum (fun i => f i + g i) = finSum f + finSum g := by
  induction n with
  | zero => simp only [finSum]; grind
  | succ m ih =>
    simp only [finSum]
    rw [ih (fun i => f i.succ) (fun i => g i.succ)]
    grind

theorem finSum_sub {n : Nat} (f g : Fin n → Rat) :
    finSum (fun i => f i - g i) = finSum f - finSum g := by
  induction n with
  | zero => simp only [finSum]; grind
  | succ m ih =>
    simp only [finSum]
    rw [ih (fun i => f i.succ) (fun i => g i.succ)]
    grind

theorem finSum_smul {n : Nat} (c : Rat) (f : Fin n → Rat) :
    finSum (fun i => c * f i) = c * finSum f := by
  induction n with
  | zero => simp only [finSum]; grind
  | succ m ih =>
    simp only [finSum]
    rw [ih (fun i => f i.succ)]
    grind

theorem finSum_nonneg {n : Nat} (f : Fin n → Rat) (hf : ∀ i, (0 : Rat) ≤ f i) :
    (0 : Rat) ≤ finSum f := by
  induction n with
  | zero => simp only [finSum]; grind
  | succ m ih =>
    simp only [finSum]
    have h0 := hf ⟨0, Nat.zero_lt_succ m⟩
    have ht := ih (fun i => f i.succ) (fun i => hf i.succ)
    grind

theorem finSum_eq_zero_of_nonneg {n : Nat} (f : Fin n → Rat)
    (hf : ∀ i, (0 : Rat) ≤ f i) (hsum : finSum f = 0) :
    ∀ i, f i = 0 := by
  induction n with
  | zero => intro i; exact Fin.elim0 i
  | succ m ih =>
    simp only [finSum] at hsum
    have h0 := hf ⟨0, Nat.zero_lt_succ m⟩
    have ht := finSum_nonneg (fun i : Fin m => f i.succ) (fun i => hf i.succ)
    have hf0 : f ⟨0, Nat.zero_lt_succ m⟩ = 0 := by grind
    have hft : finSum (fun i : Fin m => f i.succ) = 0 := by grind
    intro i
    cases i using Fin.cases with
    | zero => exact hf0
    | succ j => exact ih (fun k => f k.succ) (fun k => hf k.succ) hft j

theorem finSum_comm {m n : Nat} (f : Fin m → Fin n → Rat) :
    finSum (fun i => finSum (fun j => f i j)) =
      finSum (fun j => finSum (fun i => f i j)) := by
  induction m with
  | zero =>
    simp only [finSum]
    rw [finSum_const_zero]
  | succ m' ih =>
    simp only [finSum]
    rw [ih (fun i j => f i.succ j), ← finSum_add]

def basisVec {n : Nat} (k : Fin n) : Fin n → Rat :=
  fun i => if i = k then 1 else 0

theorem finSum_basis_mul {n : Nat} (k : Fin n) (f : Fin n → Rat) :
    finSum (fun i => (if i = k then f i else 0)) = f k := by
  induction n with
  | zero => exact Fin.elim0 k
  | succ m ih =>
    cases k using Fin.cases with
    | zero =>
      simp only [finSum]
      have htail : finSum (fun i : Fin m => if i.succ = (0 : Fin (m + 1)) then f i.succ else 0) = 0 := by
        rw [finSum_congr (g := fun _ => 0)]
        · exact finSum_const_zero m
        · intro i; simp [Fin.succ_ne_zero]
      rw [htail]
      have h0 : (⟨0, Nat.zero_lt_succ m⟩ : Fin (m + 1)) = 0 := rfl
      simp only [h0, ↓reduceIte]; grind
    | succ j =>
      simp only [finSum]
      have h0ne : (⟨0, Nat.zero_lt_succ m⟩ : Fin (m + 1)) ≠ j.succ := (Fin.succ_ne_zero j).symm
      have htail :
          finSum (fun i : Fin m => if i.succ = j.succ then f i.succ else 0) =
            finSum (fun i : Fin m => if i = j then f i.succ else 0) := by
        refine finSum_congr fun i => ?_
        simp [Fin.succ_inj]
      simp only [h0ne, ↓reduceIte, htail, ih j (fun i => f i.succ)]
      grind

def vzero {n : Nat} : Fin n → Rat := fun _ => 0
def vadd {n : Nat} (x y : Fin n → Rat) : Fin n → Rat := fun i => x i + y i
def vsub {n : Nat} (x y : Fin n → Rat) : Fin n → Rat := fun i => x i - y i
def vsmul {n : Nat} (c : Rat) (x : Fin n → Rat) : Fin n → Rat := fun i => c * x i

def inner {n : Nat} (x y : Fin n → Rat) : Rat :=
  finSum (fun i => x i * y i)

def normSq {n : Nat} (x : Fin n → Rat) : Rat :=
  inner x x

def IsOrtho {n : Nat} (x y : Fin n → Rat) : Prop :=
  inner x y = 0

theorem inner_comm {n : Nat} (x y : Fin n → Rat) : inner x y = inner y x := by
  unfold inner
  exact finSum_congr (fun i => by grind)

theorem inner_add_left {n : Nat} (x y z : Fin n → Rat) :
    inner (vadd x y) z = inner x z + inner y z := by
  unfold inner vadd
  rw [← finSum_add]
  exact finSum_congr (fun i => by grind)

theorem inner_add_right {n : Nat} (x y z : Fin n → Rat) :
    inner x (vadd y z) = inner x y + inner x z := by
  rw [inner_comm, inner_add_left, inner_comm y x, inner_comm z x]

theorem inner_sub_left {n : Nat} (x y z : Fin n → Rat) :
    inner (vsub x y) z = inner x z - inner y z := by
  unfold inner vsub
  rw [← finSum_sub]
  exact finSum_congr (fun i => by grind)

theorem inner_sub_right {n : Nat} (x y z : Fin n → Rat) :
    inner x (vsub y z) = inner x y - inner x z := by
  rw [inner_comm, inner_sub_left, inner_comm y x, inner_comm z x]

theorem inner_smul_left {n : Nat} (c : Rat) (x y : Fin n → Rat) :
    inner (vsmul c x) y = c * inner x y := by
  unfold inner vsmul
  rw [← finSum_smul]
  exact finSum_congr (fun i => by grind)

theorem inner_zero_left {n : Nat} (x : Fin n → Rat) : inner vzero x = 0 := by
  unfold inner vzero
  rw [finSum_congr (g := fun _ => 0)]
  · exact finSum_const_zero n
  · intro i; grind

theorem inner_zero_right {n : Nat} (x : Fin n → Rat) : inner x vzero = 0 := by
  rw [inner_comm, inner_zero_left]

theorem inner_basis_left {n : Nat} (k : Fin n) (x : Fin n → Rat) :
    inner (basisVec k) x = x k := by
  unfold inner basisVec
  have h : finSum (fun i => (if i = k then (1 : Rat) else 0) * x i) =
      finSum (fun i => if i = k then x i else 0) := by
    refine finSum_congr fun i => ?_
    by_cases hik : i = k <;> simp [hik]
  rw [h]
  exact finSum_basis_mul k x

theorem normSq_nonneg {n : Nat} (x : Fin n → Rat) : (0 : Rat) ≤ normSq x := by
  unfold normSq inner
  exact finSum_nonneg (fun i => x i * x i) (fun i => mul_self_nonneg (x i))

theorem normSq_eq_zero_iff {n : Nat} (x : Fin n → Rat) :
    normSq x = 0 ↔ x = vzero := by
  constructor
  · intro h
    have hall := finSum_eq_zero_of_nonneg (fun i => x i * x i)
      (fun i => mul_self_nonneg (x i)) h
    funext i
    exact (mul_self_eq_zero (x i)).mp (hall i)
  · intro h
    subst h
    exact inner_zero_left vzero

theorem normSq_add_of_ortho {n : Nat} (x y : Fin n → Rat) (h : IsOrtho x y) :
    normSq (vadd x y) = normSq x + normSq y := by
  unfold normSq IsOrtho at *
  rw [inner_add_left, inner_add_right, inner_add_right, inner_comm y x, h]
  grind

/-! ## Part 2 : Finite Cellular 2-Complexes & Discrete Hodge Operators -/

structure FiniteComplex where
  nV : Nat
  nE : Nat
  nF : Nat
  src : Fin nE → Fin nV
  tgt : Fin nE → Fin nV
  faceInc : Fin nF → Fin nE → Rat
  boundary_closed :
    ∀ (f : Fin nF) (u : Fin nV → Rat),
      finSum (fun e => faceInc f e * (u (tgt e) - u (src e))) = 0

def grad (K : FiniteComplex) (u : Fin K.nV → Rat) : Fin K.nE → Rat :=
  fun e => u (K.tgt e) - u (K.src e)

def div (K : FiniteComplex) (ω : Fin K.nE → Rat) : Fin K.nV → Rat :=
  fun v =>
    finSum (fun e => if K.tgt e = v then ω e else 0) -
    finSum (fun e => if K.src e = v then ω e else 0)

def curl (K : FiniteComplex) (ω : Fin K.nE → Rat) : Fin K.nF → Rat :=
  fun f => finSum (fun e => K.faceInc f e * ω e)

def curlAdj (K : FiniteComplex) (ψ : Fin K.nF → Rat) : Fin K.nE → Rat :=
  fun e => finSum (fun f => K.faceInc f e * ψ f)

def hodgeLaplacian (K : FiniteComplex) (ω : Fin K.nE → Rat) : Fin K.nE → Rat :=
  vadd (grad K (div K ω)) (curlAdj K (curl K ω))

def InGradRange (K : FiniteComplex) (ω : Fin K.nE → Rat) : Prop :=
  ∃ u : Fin K.nV → Rat, grad K u = ω

def InCurlAdjRange (K : FiniteComplex) (ω : Fin K.nE → Rat) : Prop :=
  ∃ ψ : Fin K.nF → Rat, curlAdj K ψ = ω

def InHarmonicSpace (K : FiniteComplex) (ω : Fin K.nE → Rat) : Prop :=
  div K ω = vzero ∧ curl K ω = vzero

theorem grad_zero (K : FiniteComplex) : grad K vzero = vzero := by
  funext e; simp only [grad, vzero]; grind

theorem grad_add (K : FiniteComplex) (u v : Fin K.nV → Rat) :
    grad K (vadd u v) = vadd (grad K u) (grad K v) := by
  funext e; simp only [grad, vadd]; grind

theorem grad_sub (K : FiniteComplex) (u v : Fin K.nV → Rat) :
    grad K (vsub u v) = vsub (grad K u) (grad K v) := by
  funext e; simp only [grad, vsub]; grind

theorem grad_smul (K : FiniteComplex) (c : Rat) (u : Fin K.nV → Rat) :
    grad K (vsmul c u) = vsmul c (grad K u) := by
  funext e; simp only [grad, vsmul]; grind

theorem curlAdj_zero (K : FiniteComplex) : curlAdj K vzero = vzero := by
  funext e
  unfold curlAdj vzero
  rw [finSum_congr (g := fun _ => 0)]
  · exact finSum_const_zero K.nF
  · intro f; grind

theorem curlAdj_add (K : FiniteComplex) (ψ₁ ψ₂ : Fin K.nF → Rat) :
    curlAdj K (vadd ψ₁ ψ₂) = vadd (curlAdj K ψ₁) (curlAdj K ψ₂) := by
  funext e
  unfold curlAdj vadd
  rw [← finSum_add]
  exact finSum_congr (fun f => by grind)

theorem curlAdj_sub (K : FiniteComplex) (ψ₁ ψ₂ : Fin K.nF → Rat) :
    curlAdj K (vsub ψ₁ ψ₂) = vsub (curlAdj K ψ₁) (curlAdj K ψ₂) := by
  funext e
  unfold curlAdj vsub
  rw [← finSum_sub]
  exact finSum_congr (fun f => by grind)

theorem curlAdj_smul (K : FiniteComplex) (c : Rat) (ψ : Fin K.nF → Rat) :
    curlAdj K (vsmul c ψ) = vsmul c (curlAdj K ψ) := by
  funext e
  unfold curlAdj vsmul
  rw [← finSum_smul]
  exact finSum_congr (fun f => by grind)

theorem div_sub (K : FiniteComplex) (ω₁ ω₂ : Fin K.nE → Rat) :
    div K (vsub ω₁ ω₂) = vsub (div K ω₁) (div K ω₂) := by
  funext v
  unfold div vsub
  have h1 :
      finSum (fun e => if K.tgt e = v then ω₁ e - ω₂ e else 0) =
        finSum (fun e => if K.tgt e = v then ω₁ e else 0) -
        finSum (fun e => if K.tgt e = v then ω₂ e else 0) := by
    rw [← finSum_sub]
    refine finSum_congr fun e => ?_
    by_cases h : K.tgt e = v <;> simp only [h, ↓reduceIte] <;> grind
  have h2 :
      finSum (fun e => if K.src e = v then ω₁ e - ω₂ e else 0) =
        finSum (fun e => if K.src e = v then ω₁ e else 0) -
        finSum (fun e => if K.src e = v then ω₂ e else 0) := by
    rw [← finSum_sub]
    refine finSum_congr fun e => ?_
    by_cases h : K.src e = v <;> simp only [h, ↓reduceIte] <;> grind
  rw [h1, h2]
  grind

theorem curl_sub (K : FiniteComplex) (ω₁ ω₂ : Fin K.nE → Rat) :
    curl K (vsub ω₁ ω₂) = vsub (curl K ω₁) (curl K ω₂) := by
  funext f
  unfold curl vsub
  rw [← finSum_sub]
  exact finSum_congr (fun e => by grind)

/-- Exact adjointness `<grad u, ω> = <u, div ω>`. -/
theorem grad_div_adjoint (K : FiniteComplex) (u : Fin K.nV → Rat) (ω : Fin K.nE → Rat) :
    inner (grad K u) ω = inner u (div K ω) := by
  unfold inner grad div
  have hsplit :
      finSum (fun e => (u (K.tgt e) - u (K.src e)) * ω e) =
        finSum (fun e => u (K.tgt e) * ω e) - finSum (fun e => u (K.src e) * ω e) := by
    rw [← finSum_sub]
    exact finSum_congr (fun e => by grind)
  rw [hsplit]
  have htgt :
      finSum (fun e => u (K.tgt e) * ω e) =
        finSum (fun v => u v * finSum (fun e => if K.tgt e = v then ω e else 0)) := by
    calc
      finSum (fun e => u (K.tgt e) * ω e)
          = finSum (fun e => finSum (fun v => if v = K.tgt e then u v * ω e else 0)) := by
              refine finSum_congr fun e => ?_
              rw [finSum_basis_mul (K.tgt e) (fun v => u v * ω e)]
      _ = finSum (fun v => finSum (fun e => if v = K.tgt e then u v * ω e else 0)) :=
            finSum_comm _
      _ = finSum (fun v => u v * finSum (fun e => if K.tgt e = v then ω e else 0)) := by
            refine finSum_congr fun v => ?_
            rw [← finSum_smul]
            refine finSum_congr fun e => ?_
            by_cases h : K.tgt e = v
            · subst h; simp
            · have hne : v ≠ K.tgt e := fun heq => h heq.symm
              simp only [h, hne, ↓reduceIte]; grind
  have hsrc :
      finSum (fun e => u (K.src e) * ω e) =
        finSum (fun v => u v * finSum (fun e => if K.src e = v then ω e else 0)) := by
    calc
      finSum (fun e => u (K.src e) * ω e)
          = finSum (fun e => finSum (fun v => if v = K.src e then u v * ω e else 0)) := by
              refine finSum_congr fun e => ?_
              rw [finSum_basis_mul (K.src e) (fun v => u v * ω e)]
      _ = finSum (fun v => finSum (fun e => if v = K.src e then u v * ω e else 0)) :=
            finSum_comm _
      _ = finSum (fun v => u v * finSum (fun e => if K.src e = v then ω e else 0)) := by
            refine finSum_congr fun v => ?_
            rw [← finSum_smul]
            refine finSum_congr fun e => ?_
            by_cases h : K.src e = v
            · subst h; simp
            · have hne : v ≠ K.src e := fun heq => h heq.symm
              simp only [h, hne, ↓reduceIte]; grind
  rw [htgt, hsrc, ← finSum_sub]
  exact finSum_congr (fun v => by grind)

/-- Exact adjointness `<curl ω, ψ> = <ω, curlAdj ψ>`. -/
theorem curl_curlAdj_adjoint (K : FiniteComplex) (ω : Fin K.nE → Rat) (ψ : Fin K.nF → Rat) :
    inner (curl K ω) ψ = inner ω (curlAdj K ψ) := by
  unfold inner curl curlAdj
  calc
    finSum (fun f => finSum (fun e => K.faceInc f e * ω e) * ψ f)
        = finSum (fun f => finSum (fun e => (K.faceInc f e * ω e) * ψ f)) := by
            refine finSum_congr fun f => ?_
            calc
              finSum (fun e => K.faceInc f e * ω e) * ψ f
                  = ψ f * finSum (fun e => K.faceInc f e * ω e) := by grind
              _ = finSum (fun e => ψ f * (K.faceInc f e * ω e)) := by rw [← finSum_smul]
              _ = finSum (fun e => (K.faceInc f e * ω e) * ψ f) :=
                    finSum_congr (fun e => by grind)
    _ = finSum (fun e => finSum (fun f => ω e * (K.faceInc f e * ψ f))) := by
          rw [finSum_comm]
          exact finSum_congr fun e => finSum_congr fun f => by grind
    _ = finSum (fun e => ω e * finSum (fun f => K.faceInc f e * ψ f)) := by
          refine finSum_congr fun e => ?_
          rw [finSum_smul]

theorem curl_comp_grad_eq_zero (K : FiniteComplex) (u : Fin K.nV → Rat) :
    curl K (grad K u) = vzero := by
  funext f
  exact K.boundary_closed f u

theorem div_comp_curlAdj_eq_zero (K : FiniteComplex) (ψ : Fin K.nF → Rat) :
    div K (curlAdj K ψ) = vzero := by
  rw [← normSq_eq_zero_iff]
  unfold normSq
  rw [← grad_div_adjoint, ← curl_curlAdj_adjoint, curl_comp_grad_eq_zero]
  exact inner_zero_left ψ

theorem ker_hodgeLaplacian_iff_harmonic (K : FiniteComplex) (ω : Fin K.nE → Rat) :
    hodgeLaplacian K ω = vzero ↔ InHarmonicSpace K ω := by
  constructor
  · intro hL
    have h0 : inner ω (hodgeLaplacian K ω) = 0 := by rw [hL]; exact inner_zero_right ω
    have hsplit : inner ω (hodgeLaplacian K ω) = normSq (div K ω) + normSq (curl K ω) := by
      unfold hodgeLaplacian normSq
      rw [inner_add_right, inner_comm ω (grad K (div K ω)), grad_div_adjoint,
          ← curl_curlAdj_adjoint]
    rw [hsplit] at h0
    have hd0 : (0 : Rat) ≤ normSq (div K ω) := normSq_nonneg (div K ω)
    have hc0 : (0 : Rat) ≤ normSq (curl K ω) := normSq_nonneg (curl K ω)
    have hd : normSq (div K ω) = 0 := by grind
    have hc : normSq (curl K ω) = 0 := by grind
    exact ⟨(normSq_eq_zero_iff _).mp hd, (normSq_eq_zero_iff _).mp hc⟩
  · rintro ⟨hd, hc⟩
    unfold hodgeLaplacian
    rw [hd, hc, grad_zero, curlAdj_zero]
    funext e; simp only [vadd, vzero]; grind

theorem hodge_pairwise_orthogonal (K : FiniteComplex)
    (u : Fin K.nV → Rat) (ψ : Fin K.nF → Rat)
    (h : Fin K.nE → Rat) (hh : InHarmonicSpace K h) :
    IsOrtho (grad K u) (curlAdj K ψ) ∧
    IsOrtho (grad K u) h ∧
    IsOrtho (curlAdj K ψ) h := by
  rcases hh with ⟨hd, hc⟩
  refine ⟨?_, ?_, ?_⟩
  · unfold IsOrtho; rw [grad_div_adjoint, div_comp_curlAdj_eq_zero]; exact inner_zero_right u
  · unfold IsOrtho; rw [grad_div_adjoint, hd]; exact inner_zero_right u
  · unfold IsOrtho; rw [inner_comm, ← curl_curlAdj_adjoint, hc]; exact inner_zero_left ψ

/-! ### Constructive Gram-Schmidt Orthogonal Projection & `hodge_decomposition_exists_unique` -/

def projList {n : Nat} : List (Fin n → Rat) → (Fin n → Rat) → (Fin n → Rat)
  | [], _ => vzero
  | b :: bs, v => vadd (vsmul (inner v b / normSq b) b) (projList bs v)

def OrthBasis {n : Nat} : List (Fin n → Rat) → Prop
  | [] => True
  | b :: bs => (0 : Rat) < normSq b ∧ (∀ b' ∈ bs, IsOrtho b b') ∧ OrthBasis bs

theorem inner_projList_of_ortho_all {n : Nat} (B : List (Fin n → Rat))
    (v x : Fin n → Rat) (horth : ∀ b ∈ B, IsOrtho b x) :
    inner (projList B v) x = 0 := by
  induction B with
  | nil => simp [projList, inner_zero_left]
  | cons b bs ih =>
    simp only [projList]
    rw [inner_add_left, inner_smul_left]
    have hb : inner b x = 0 := horth b (by simp)
    have hbs : inner (projList bs v) x = 0 := ih (fun b' hb' => horth b' (by simp [hb']))
    rw [hb, hbs]
    grind

theorem inner_projList_mem {n : Nat} (B : List (Fin n → Rat)) (hB : OrthBasis B)
    (v b : Fin n → Rat) (hb : b ∈ B) :
    inner (projList B v) b = inner v b := by
  induction B with
  | nil => contradiction
  | cons b0 bs ih =>
    rcases hB with ⟨hpos0, horth0, hBs⟩
    simp only [List.mem_cons] at hb
    simp only [projList]
    rw [inner_add_left, inner_smul_left]
    rcases hb with rfl | hmem
    · have htail : inner (projList bs v) b = 0 := by
        refine inner_projList_of_ortho_all bs v b (fun b' hb' => ?_)
        have h := horth0 b' hb'
        unfold IsOrtho at h ⊢
        rw [inner_comm]; exact h
      rw [htail]
      change (inner v b / normSq b) * normSq b + 0 = inner v b
      have hne : normSq b ≠ 0 := ne_zero_of_pos hpos0
      grind
    · have hhead : inner b0 b = 0 := horth0 b hmem
      have htail := ih hBs hmem
      rw [hhead, htail]
      grind

theorem residual_ortho_mem {n : Nat} (B : List (Fin n → Rat)) (hB : OrthBasis B)
    (v b : Fin n → Rat) (hb : b ∈ B) :
    IsOrtho (vsub v (projList B v)) b := by
  unfold IsOrtho
  rw [inner_sub_left, inner_projList_mem B hB v b hb]
  grind

def gramSchmidt {n : Nat} : List (Fin n → Rat) → List (Fin n → Rat)
  | [] => []
  | g :: gs =>
    let B := gramSchmidt gs
    let r := vsub g (projList B g)
    if normSq r = 0 then B else r :: B

theorem gramSchmidt_orthBasis {n : Nat} (gens : List (Fin n → Rat)) :
    OrthBasis (gramSchmidt gens) := by
  induction gens with
  | nil => simp [gramSchmidt, OrthBasis]
  | cons g gs ih =>
    simp only [gramSchmidt]
    by_cases hr : normSq (vsub g (projList (gramSchmidt gs) g)) = 0
    · simp only [hr, ↓reduceIte]; exact ih
    · simp only [hr, ↓reduceIte, OrthBasis]
      have hnn := normSq_nonneg (vsub g (projList (gramSchmidt gs) g))
      have hpos : (0 : Rat) < normSq (vsub g (projList (gramSchmidt gs) g)) := by grind
      refine ⟨hpos, ?_, ih⟩
      intro b' hb'
      exact residual_ortho_mem (gramSchmidt gs) ih g b' hb'

theorem mem_gramSchmidt_tail {n : Nat} (g : Fin n → Rat) (gs : List (Fin n → Rat))
    {b : Fin n → Rat} (hb : b ∈ gramSchmidt gs) :
    b ∈ gramSchmidt (g :: gs) := by
  simp only [gramSchmidt]
  by_cases hr : normSq (vsub g (projList (gramSchmidt gs) g)) = 0
  · simp [hr, hb]
  · simp [hr, hb]

theorem ortho_gens_of_ortho_gramSchmidt {n : Nat} (gens : List (Fin n → Rat))
    (x : Fin n → Rat) (hx : ∀ b ∈ gramSchmidt gens, IsOrtho x b) :
    ∀ g ∈ gens, IsOrtho x g := by
  induction gens with
  | nil => intro _ h; contradiction
  | cons g gs ih =>
    have hx_tail : ∀ b ∈ gramSchmidt gs, IsOrtho x b :=
      fun b hb => hx b (mem_gramSchmidt_tail g gs hb)
    intro g' hg'
    simp only [List.mem_cons] at hg'
    rcases hg' with rfl | hmem
    · let B := gramSchmidt gs
      let r := vsub g' (projList B g')
      have hx_proj : inner x (projList B g') = 0 := by
        rw [inner_comm]
        exact inner_projList_of_ortho_all B g' x (fun b hb => by
          unfold IsOrtho; rw [inner_comm]; exact hx_tail b hb)
      by_cases hr : normSq r = 0
      · have hr0 : r = vzero := (normSq_eq_zero_iff r).mp hr
        have hg_eq : g' = projList B g' := by
          funext i
          have hi : (vsub g' (projList B g')) i = 0 := congrFun hr0 i
          simp only [vsub] at hi; grind
        unfold IsOrtho; rw [hg_eq, hx_proj]
      · have hr_mem : r ∈ gramSchmidt (g' :: gs) := by
          simp [gramSchmidt, B, r, hr]
        have hx_r : inner x r = 0 := hx r hr_mem
        unfold IsOrtho
        have hg_eq : g' = vadd r (projList B g') := by
          funext i; simp only [r, vadd, vsub]; grind
        rw [hg_eq, inner_add_right, hx_r, hx_proj]
        grind
    · exact ih hx_tail g' hmem

theorem projList_closed {n : Nat} (P : (Fin n → Rat) → Prop)
    (h0 : P vzero)
    (hadd : ∀ x y, P x → P y → P (vadd x y))
    (hsmul : ∀ c x, P x → P (vsmul c x))
    (B : List (Fin n → Rat)) (hB : ∀ b ∈ B, P b) (v : Fin n → Rat) :
    P (projList B v) := by
  induction B with
  | nil => exact h0
  | cons b bs ih =>
    simp only [projList]
    exact hadd _ _
      (hsmul _ b (hB b (by simp)))
      (ih (fun b' hb' => hB b' (by simp [hb'])))

theorem gramSchmidt_closed {n : Nat} (P : (Fin n → Rat) → Prop)
    (h0 : P vzero)
    (hadd : ∀ x y, P x → P y → P (vadd x y))
    (hsub : ∀ x y, P x → P y → P (vsub x y))
    (hsmul : ∀ c x, P x → P (vsmul c x))
    (gens : List (Fin n → Rat)) (hgens : ∀ g ∈ gens, P g) :
    ∀ b ∈ gramSchmidt gens, P b := by
  induction gens with
  | nil => intro _ h; contradiction
  | cons g gs ih =>
    have htail : ∀ b ∈ gramSchmidt gs, P b :=
      fun b hb => ih (fun g' hg' => hgens g' (by simp [hg'])) b hb
    simp only [gramSchmidt]
    by_cases hr : normSq (vsub g (projList (gramSchmidt gs) g)) = 0
    · simp [hr]; exact htail
    · simp only [hr, ↓reduceIte, List.mem_cons]
      intro b hb
      rcases hb with rfl | hmem
      · exact hsub g _ (hgens g (by simp))
          (projList_closed P h0 hadd hsmul (gramSchmidt gs) htail g)
      · exact htail b hmem

theorem mem_finRange (n : Nat) (i : Fin n) : i ∈ List.finRange n := by
  simp [List.mem_finRange]

/-- **Existence and Uniqueness of the Discrete Orthogonal Hodge Decomposition (`WP1b`)**:
    Every edge 1-cochain `ω` decomposes uniquely as `ω = ω_g + ω_c + ω_h` with
    `ω_g ∈ Im(grad)`, `ω_c ∈ Im(curlAdj)`, and `ω_h ∈ ker(div) ∩ ker(curl)`,
    satisfying the exact Pythagorean identity `‖ω‖² = ‖ω_g‖² + ‖ω_c‖² + ‖ω_h‖²`. -/
theorem hodge_decomposition_exists_unique (K : FiniteComplex) (ω : Fin K.nE → Rat) :
    ∃ (ω_g ω_c ω_h : Fin K.nE → Rat),
      InGradRange K ω_g ∧
      InCurlAdjRange K ω_c ∧
      InHarmonicSpace K ω_h ∧
      ω = vadd (vadd ω_g ω_c) ω_h ∧
      normSq ω = normSq ω_g + normSq ω_c + normSq ω_h ∧
      (∀ (ω_g' ω_c' ω_h' : Fin K.nE → Rat),
        InGradRange K ω_g' → InCurlAdjRange K ω_c' → InHarmonicSpace K ω_h' →
        ω = vadd (vadd ω_g' ω_c') ω_h' →
        ω_g' = ω_g ∧ ω_c' = ω_c ∧ ω_h' = ω_h) := by
  have hG0 : InGradRange K vzero := ⟨vzero, grad_zero K⟩
  have hGadd : ∀ x y, InGradRange K x → InGradRange K y → InGradRange K (vadd x y) := by
    rintro x y ⟨u, rfl⟩ ⟨v, rfl⟩; exact ⟨vadd u v, grad_add K u v⟩
  have hGsub : ∀ x y, InGradRange K x → InGradRange K y → InGradRange K (vsub x y) := by
    rintro x y ⟨u, rfl⟩ ⟨v, rfl⟩; exact ⟨vsub u v, grad_sub K u v⟩
  have hGsmul : ∀ c x, InGradRange K x → InGradRange K (vsmul c x) := by
    rintro c x ⟨u, rfl⟩; exact ⟨vsmul c u, grad_smul K c u⟩
  have hC0 : InCurlAdjRange K vzero := ⟨vzero, curlAdj_zero K⟩
  have hCadd : ∀ x y, InCurlAdjRange K x → InCurlAdjRange K y → InCurlAdjRange K (vadd x y) := by
    rintro x y ⟨u, rfl⟩ ⟨v, rfl⟩; exact ⟨vadd u v, curlAdj_add K u v⟩
  have hCsub : ∀ x y, InCurlAdjRange K x → InCurlAdjRange K y → InCurlAdjRange K (vsub x y) := by
    rintro x y ⟨u, rfl⟩ ⟨v, rfl⟩; exact ⟨vsub u v, curlAdj_sub K u v⟩
  have hCsmul : ∀ c x, InCurlAdjRange K x → InCurlAdjRange K (vsmul c x) := by
    rintro c x ⟨u, rfl⟩; exact ⟨vsmul c u, curlAdj_smul K c u⟩
  let gensG := (List.finRange K.nV).map (fun v => grad K (basisVec v))
  let gensC := (List.finRange K.nF).map (fun f => curlAdj K (basisVec f))
  let BG := gramSchmidt gensG
  let BC := gramSchmidt gensC
  let ω_g := projList BG ω
  let ω_c := projList BC ω
  let ω_h := vsub (vsub ω ω_g) ω_c
  have hBG_in : ∀ b ∈ BG, InGradRange K b := by
    refine gramSchmidt_closed (InGradRange K) hG0 hGadd hGsub hGsmul gensG ?_
    intro g hg
    simp only [gensG, List.mem_map] at hg
    rcases hg with ⟨v, _, rfl⟩
    exact ⟨basisVec v, rfl⟩
  have hBC_in : ∀ b ∈ BC, InCurlAdjRange K b := by
    refine gramSchmidt_closed (InCurlAdjRange K) hC0 hCadd hCsub hCsmul gensC ?_
    intro g hg
    simp only [gensC, List.mem_map] at hg
    rcases hg with ⟨f, _, rfl⟩
    exact ⟨basisVec f, rfl⟩
  have hωg : InGradRange K ω_g :=
    projList_closed (InGradRange K) hG0 hGadd hGsmul BG hBG_in ω
  have hωc : InCurlAdjRange K ω_c :=
    projList_closed (InCurlAdjRange K) hC0 hCadd hCsmul BC hBC_in ω
  have hdiv_res : div K (vsub ω ω_g) = vzero := by
    have horth_BG : ∀ b ∈ BG, IsOrtho (vsub ω ω_g) b :=
      fun b hb => residual_ortho_mem BG (gramSchmidt_orthBasis gensG) ω b hb
    have horth_gensG := ortho_gens_of_ortho_gramSchmidt gensG (vsub ω ω_g) horth_BG
    funext v
    have hmem : grad K (basisVec v) ∈ gensG :=
      List.mem_map.mpr ⟨v, mem_finRange K.nV v, rfl⟩
    have ho : inner (vsub ω ω_g) (grad K (basisVec v)) = 0 := horth_gensG _ hmem
    rw [inner_comm, grad_div_adjoint, inner_basis_left] at ho
    exact ho
  have hcurl_res : curl K (vsub ω ω_c) = vzero := by
    have horth_BC : ∀ b ∈ BC, IsOrtho (vsub ω ω_c) b :=
      fun b hb => residual_ortho_mem BC (gramSchmidt_orthBasis gensC) ω b hb
    have horth_gensC := ortho_gens_of_ortho_gramSchmidt gensC (vsub ω ω_c) horth_BC
    funext f
    have hmem : curlAdj K (basisVec f) ∈ gensC :=
      List.mem_map.mpr ⟨f, mem_finRange K.nF f, rfl⟩
    have ho : inner (vsub ω ω_c) (curlAdj K (basisVec f)) = 0 := horth_gensC _ hmem
    rw [← curl_curlAdj_adjoint, inner_comm, inner_basis_left] at ho
    exact ho
  have hωh : InHarmonicSpace K ω_h := by
    rcases hωg with ⟨u0, hu0⟩
    rcases hωc with ⟨ψ0, hψ0⟩
    constructor
    · dsimp [ω_h]
      rw [div_sub, hdiv_res, ← hψ0, div_comp_curlAdj_eq_zero]
      funext v; simp only [vsub, vzero]; grind
    · have hswap : ω_h = vsub (vsub ω ω_c) ω_g := by
        funext e; simp only [ω_h, vsub]; grind
      rw [hswap, curl_sub, hcurl_res, ← hu0, curl_comp_grad_eq_zero]
      funext f; simp only [vsub, vzero]; grind
  have hsum : ω = vadd (vadd ω_g ω_c) ω_h := by
    funext e; simp only [ω_h, vadd, vsub]; grind
  have hpyth : normSq ω = normSq ω_g + normSq ω_c + normSq ω_h := by
    rcases hωg with ⟨u0, hu0⟩
    rcases hωc with ⟨ψ0, hψ0⟩
    have horth := hodge_pairwise_orthogonal K u0 ψ0 ω_h hωh
    rw [hu0, hψ0] at horth
    have ho12 : IsOrtho ω_g ω_c := horth.1
    have ho12_3 : IsOrtho (vadd ω_g ω_c) ω_h := by
      unfold IsOrtho
      rw [inner_add_left, horth.2.1, horth.2.2]; grind
    conv => lhs; rw [hsum]
    rw [normSq_add_of_ortho _ _ ho12_3, normSq_add_of_ortho _ _ ho12]
  refine ⟨ω_g, ω_c, ω_h, hωg, hωc, hωh, hsum, hpyth, ?_⟩
  intro ω_g' ω_c' ω_h' hg' hc' hh' hsum'
  have hdg : InGradRange K (vsub ω_g' ω_g) := hGsub _ _ hg' hωg
  have hdc : InCurlAdjRange K (vsub ω_c' ω_c) := hCsub _ _ hc' hωc
  have hdh : InHarmonicSpace K (vsub ω_h' ω_h) := by
    refine ⟨?_, ?_⟩
    · rw [div_sub, hh'.1, hωh.1]; funext v; simp only [vsub, vzero]; grind
    · rw [curl_sub, hh'.2, hωh.2]; funext f; simp only [vsub, vzero]; grind
  rcases hdg with ⟨du, hdu⟩
  rcases hdc with ⟨dψ, hdψ⟩
  let dg := vsub ω_g' ω_g
  let dc := vsub ω_c' ω_c
  let dh := vsub ω_h' ω_h
  have hzero_sum : vadd (vadd dg dc) dh = vzero := by
    funext e
    have he1 := congrFun hsum e
    have he2 := congrFun hsum' e
    simp only [dg, dc, dh, vadd, vsub, vzero] at he1 he2 ⊢
    grind
  have horth_d := hodge_pairwise_orthogonal K du dψ dh hdh
  rw [hdu, hdψ] at horth_d
  have ho_d : IsOrtho (vadd dg dc) dh := by
    unfold IsOrtho; rw [inner_add_left, horth_d.2.1, horth_d.2.2]; grind
  have hnorm0 : normSq (vadd (vadd dg dc) dh) = 0 :=
    (normSq_eq_zero_iff _).mpr hzero_sum
  rw [normSq_add_of_ortho _ _ ho_d, normSq_add_of_ortho _ _ horth_d.1] at hnorm0
  have hn1 := normSq_nonneg dg
  have hn2 := normSq_nonneg dc
  have hn3 := normSq_nonneg dh
  have hzg : dg = vzero := (normSq_eq_zero_iff dg).mp (by grind)
  have hzc : dc = vzero := (normSq_eq_zero_iff dc).mp (by grind)
  have hzh : dh = vzero := (normSq_eq_zero_iff dh).mp (by grind)
  refine ⟨?_, ?_, ?_⟩
  · funext e; have := congrFun hzg e; simp only [dg, vsub, vzero] at this; grind
  · funext e; have := congrFun hzc e; simp only [dc, vsub, vzero] at this; grind
  · funext e; have := congrFun hzh e; simp only [dh, vsub, vzero] at this; grind

/-- Additive potential shifts `ω ↦ ω + grad φ` leave the frustrated sector `(ω_c, ω_h)` invariant. -/
theorem hodge_frustration_gauge_invariant (K : FiniteComplex)
    (ω ω_g ω_c ω_h : Fin K.nE → Rat) (φ : Fin K.nV → Rat)
    (hg : InGradRange K ω_g)
    (hc : InCurlAdjRange K ω_c)
    (hh : InHarmonicSpace K ω_h)
    (hdec : ω = vadd (vadd ω_g ω_c) ω_h) :
    ∃ ω_g', InGradRange K ω_g' ∧
      vadd ω (grad K φ) = vadd (vadd ω_g' ω_c) ω_h ∧
      normSq (vadd ω_c ω_h) = normSq ω_c + normSq ω_h := by
  rcases hg with ⟨u, rfl⟩
  rcases hc with ⟨ψ, rfl⟩
  refine ⟨grad K (vadd u φ), ⟨vadd u φ, rfl⟩, ?_, ?_⟩
  · rw [grad_add, hdec]; funext e; simp only [vadd]; grind
  · have horth := (hodge_pairwise_orthogonal K u ψ ω_h hh).2.2
    exact normSq_add_of_ortho (curlAdj K ψ) ω_h horth

/-! ## Part 3 : Signed Ising Graphs & `ℤ₂` Gauge Invariance -/

def IsSignField {n : Nat} (s : Fin n → Rat) : Prop :=
  ∀ i : Fin n, s i = 1 ∨ s i = -1

theorem signField_mul_self {n : Nat} {s : Fin n → Rat} (hs : IsSignField s) (i : Fin n) :
    s i * s i = 1 := by
  rcases hs i with h | h <;> rw [h] <;> grind

def gaugeTransform (K : FiniteComplex) (s : Fin K.nV → Rat) (J : Fin K.nE → Rat) :
    Fin K.nE → Rat :=
  fun e => s (K.tgt e) * J e * s (K.src e)

def isingEnergy (K : FiniteComplex) (J : Fin K.nE → Rat) (σ : Fin K.nV → Rat) : Rat :=
  -finSum (fun e => J e * σ (K.src e) * σ (K.tgt e))

def IsBalanced (K : FiniteComplex) (J : Fin K.nE → Rat) : Prop :=
  ∃ s : Fin K.nV → Rat, IsSignField s ∧ ∀ e : Fin K.nE, gaugeTransform K s J e = 1

def twistedGrad (K : FiniteComplex) (J : Fin K.nE → Rat) (u : Fin K.nV → Rat) :
    Fin K.nE → Rat :=
  fun e => u (K.tgt e) - J e * u (K.src e)

def twistedDirichlet (K : FiniteComplex) (J : Fin K.nE → Rat) (u : Fin K.nV → Rat) : Rat :=
  normSq (twistedGrad K J u)

/-- Exact `ℤ₂` gauge invariance of the relaxed/discrete Ising Hamiltonian. -/
theorem isingEnergy_gauge_invariant (K : FiniteComplex)
    (J : Fin K.nE → Rat) (s σ : Fin K.nV → Rat) (hs : IsSignField s) :
    isingEnergy K (gaugeTransform K s J) (fun v => s v * σ v) = isingEnergy K J σ := by
  unfold isingEnergy gaugeTransform
  have hsum :
      finSum (fun e => s (K.tgt e) * J e * s (K.src e) * (s (K.src e) * σ (K.src e)) * (s (K.tgt e) * σ (K.tgt e))) =
      finSum (fun e => J e * σ (K.src e) * σ (K.tgt e)) := by
    refine finSum_congr fun e => ?_
    have h1 := signField_mul_self hs (K.src e)
    have h2 := signField_mul_self hs (K.tgt e)
    calc
      s (K.tgt e) * J e * s (K.src e) * (s (K.src e) * σ (K.src e)) * (s (K.tgt e) * σ (K.tgt e))
          = J e * σ (K.src e) * σ (K.tgt e) * (s (K.src e) * s (K.src e)) * (s (K.tgt e) * s (K.tgt e)) := by grind
      _ = J e * σ (K.src e) * σ (K.tgt e) := by rw [h1, h2]; grind
  rw [hsum]

/-- Exact `ℤ₂` gauge invariance of the twisted Dirichlet energy `‖d_J u‖²`. -/
theorem twistedDirichlet_gauge_invariant (K : FiniteComplex)
    (J : Fin K.nE → Rat) (s u : Fin K.nV → Rat) (hs : IsSignField s) :
    twistedDirichlet K (gaugeTransform K s J) (fun v => s v * u v) =
      twistedDirichlet K J u := by
  unfold twistedDirichlet normSq inner twistedGrad gaugeTransform
  refine finSum_congr fun e => ?_
  have h1 := signField_mul_self hs (K.src e)
  have h2 := signField_mul_self hs (K.tgt e)
  have hfact :
      s (K.tgt e) * u (K.tgt e) - s (K.tgt e) * J e * s (K.src e) * (s (K.src e) * u (K.src e)) =
        s (K.tgt e) * (u (K.tgt e) - J e * u (K.src e)) := by
    calc
      s (K.tgt e) * u (K.tgt e) - s (K.tgt e) * J e * s (K.src e) * (s (K.src e) * u (K.src e))
          = s (K.tgt e) * u (K.tgt e) - s (K.tgt e) * J e * (s (K.src e) * s (K.src e)) * u (K.src e) := by grind
      _ = s (K.tgt e) * (u (K.tgt e) - J e * u (K.src e)) := by rw [h1]; grind
  rw [hfact]
  calc
    (s (K.tgt e) * (u (K.tgt e) - J e * u (K.src e))) *
      (s (K.tgt e) * (u (K.tgt e) - J e * u (K.src e)))
        = (s (K.tgt e) * s (K.tgt e)) * ((u (K.tgt e) - J e * u (K.src e)) * (u (K.tgt e) - J e * u (K.src e))) := by grind
    _ = (u (K.tgt e) - J e * u (K.src e)) * (u (K.tgt e) - J e * u (K.src e)) := by rw [h2]; grind

theorem isBalanced_iff_signField_in_ker_twistedGrad (K : FiniteComplex)
    (J : Fin K.nE → Rat) (hJ : IsSignField J) :
    IsBalanced K J ↔ ∃ s : Fin K.nV → Rat, IsSignField s ∧ twistedGrad K J s = vzero := by
  constructor
  · rintro ⟨s, hs, hbal⟩
    refine ⟨s, hs, ?_⟩
    funext e
    have h1 := hbal e
    unfold gaugeTransform at h1
    have ht := signField_mul_self hs (K.tgt e)
    unfold twistedGrad vzero
    have hmul : s (K.tgt e) * (s (K.tgt e) * J e * s (K.src e)) = s (K.tgt e) * 1 :=
      congrArg (s (K.tgt e) * ·) h1
    have hlin : J e * s (K.src e) = s (K.tgt e) := by
      calc
        J e * s (K.src e) = (s (K.tgt e) * s (K.tgt e)) * (J e * s (K.src e)) := by rw [ht]; grind
        _ = s (K.tgt e) * (s (K.tgt e) * J e * s (K.src e)) := by grind
        _ = s (K.tgt e) := by rw [hmul]; grind
    grind
  · rintro ⟨s, hs, hker⟩
    refine ⟨s, hs, fun e => ?_⟩
    have he : s (K.tgt e) - J e * s (K.src e) = 0 := congrFun hker e
    have hs1 := signField_mul_self hs (K.src e)
    have hje := signField_mul_self hJ e
    unfold gaugeTransform
    have hst : s (K.tgt e) = J e * s (K.src e) := by grind
    rw [hst]
    calc
      J e * s (K.src e) * J e * s (K.src e) = (J e * J e) * (s (K.src e) * s (K.src e)) := by grind
      _ = 1 := by rw [hje, hs1]; grind

/-! ## Part 4 : Positive Control (`K₃` Frustrated) & Negative Control (`P₃` Balanced Tree) -/

def triangleK3 : FiniteComplex where
  nV := 3
  nE := 3
  nF := 1
  src e := e
  tgt e := ⟨(e.val + 1) % 3, Nat.mod_lt _ (by decide)⟩
  faceInc _ _ := 1
  boundary_closed _ u := by
    simp only [finSum, Fin.succ]
    grind

def afmK3 : Fin triangleK3.nE → Rat := fun _ => -1

/-- Positive control: the antiferromagnetic triangle `K₃` is strictly frustrated (`¬ IsBalanced`). -/
theorem triangleK3_afm_frustrated : ¬ IsBalanced triangleK3 afmK3 := by
  rintro ⟨s, hs, hbal⟩
  let e0 : Fin triangleK3.nE := ⟨0, by decide⟩
  let e1 : Fin triangleK3.nE := ⟨1, by decide⟩
  let e2 : Fin triangleK3.nE := ⟨2, by decide⟩
  let v0 : Fin triangleK3.nV := ⟨0, by decide⟩
  let v1 : Fin triangleK3.nV := ⟨1, by decide⟩
  let v2 : Fin triangleK3.nV := ⟨2, by decide⟩
  have h0 := hbal e0
  have h1 := hbal e1
  have h2 := hbal e2
  unfold gaugeTransform afmK3 at h0 h1 h2
  have ht0 : triangleK3.tgt e0 = v1 := by decide
  have ht1 : triangleK3.tgt e1 = v2 := by decide
  have ht2 : triangleK3.tgt e2 = v0 := by decide
  have hs0_eq : triangleK3.src e0 = v0 := rfl
  have hs1_eq : triangleK3.src e1 = v1 := rfl
  have hs2_eq : triangleK3.src e2 = v2 := rfl
  rw [ht0, hs0_eq] at h0
  rw [ht1, hs1_eq] at h1
  rw [ht2, hs2_eq] at h2
  have s0 := signField_mul_self hs v0
  have s1 := signField_mul_self hs v1
  have s2 := signField_mul_self hs v2
  have hprod : (s v1 * (-1) * s v0) * (s v2 * (-1) * s v1) * (s v0 * (-1) * s v2) = 1 := by
    rw [h0, h1, h2]; grind
  have hneg : (s v1 * (-1) * s v0) * (s v2 * (-1) * s v1) * (s v0 * (-1) * s v2) = -1 := by
    calc
      (s v1 * (-1) * s v0) * (s v2 * (-1) * s v1) * (s v0 * (-1) * s v2)
          = -((s v0 * s v0) * (s v1 * s v1) * (s v2 * s v2)) := by grind
      _ = -1 := by rw [s0, s1, s2]; grind
  grind

theorem triangleK3_circulation_in_curlAdj :
    InCurlAdjRange triangleK3 (fun _ => (1 : Rat)) ∧
    ∀ u : Fin triangleK3.nV → Rat, IsOrtho (grad triangleK3 u) (fun _ => (1 : Rat)) := by
  constructor
  · refine ⟨fun _ => 1, ?_⟩
    funext e
    change (1 : Rat) * 1 + 0 = 1
    grind
  · intro u
    unfold IsOrtho inner grad triangleK3
    simp only [finSum, Fin.succ]
    grind

def treeP3 : FiniteComplex where
  nV := 3
  nE := 2
  nF := 0
  src e := ⟨e.val, by omega⟩
  tgt e := ⟨e.val + 1, by omega⟩
  faceInc f := Fin.elim0 f
  boundary_closed f := Fin.elim0 f

/-- Negative control: the 3-vertex tree `P₃` is balanced for EVERY `±1` coupling field `J`. -/
theorem treeP3_always_balanced (J : Fin treeP3.nE → Rat) (hJ : IsSignField J) :
    IsBalanced treeP3 J := by
  let e0 : Fin treeP3.nE := ⟨0, by decide⟩
  let e1 : Fin treeP3.nE := ⟨1, by decide⟩
  let s : Fin treeP3.nV → Rat := fun v =>
    if v.val = 0 then 1
    else if v.val = 1 then J e0
    else J e1 * J e0
  refine ⟨s, ?_, ?_⟩
  · intro ⟨v, hv⟩
    have hv3 : v = 0 ∨ v = 1 ∨ v = 2 := by change v < 3 at hv; omega
    rcases hv3 with rfl | rfl | rfl
    · left; rfl
    · exact hJ e0
    · dsimp [s]
      rcases hJ e0 with h0 | h0 <;> rcases hJ e1 with h1 | h1 <;> rw [h0, h1] <;> grind
  · intro ⟨e, he⟩
    have h0 := signField_mul_self hJ e0
    have h1 := signField_mul_self hJ e1
    have he2 : e = 0 ∨ e = 1 := by change e < 2 at he; omega
    rcases he2 with rfl | rfl
    · change J e0 * J e0 * 1 = 1
      grind
    · change (J e1 * J e0) * J e1 * J e0 = 1
      calc
        (J e1 * J e0) * J e1 * J e0 = (J e1 * J e1) * (J e0 * J e0) := by grind
        _ = 1 := by rw [h1, h0]; grind

/-- Negative control: `P₃` has trivial `H¹` and every edge cochain is an exact gradient. -/
theorem treeP3_harmonic_trivial (ω : Fin treeP3.nE → Rat) :
    (InHarmonicSpace treeP3 ω → ω = vzero) ∧ InGradRange treeP3 ω := by
  let e0 : Fin treeP3.nE := ⟨0, by decide⟩
  let e1 : Fin treeP3.nE := ⟨1, by decide⟩
  let v0 : Fin treeP3.nV := ⟨0, by decide⟩
  let v2 : Fin treeP3.nV := ⟨2, by decide⟩
  constructor
  · rintro ⟨hd, _⟩
    have h0 : div treeP3 ω v0 = 0 := congrFun hd v0
    have h2 : div treeP3 ω v2 = 0 := congrFun hd v2
    change (0 + (0 + 0)) - (ω e0 + (0 + 0)) = 0 at h0
    change (0 + (ω e1 + 0)) - (0 + (0 + 0)) = 0 at h2
    funext ⟨e, he⟩
    have he2 : e = 0 ∨ e = 1 := by change e < 2 at he; omega
    rcases he2 with rfl | rfl
    · change ω e0 = 0; grind
    · change ω e1 = 0; grind
  · let u : Fin treeP3.nV → Rat := fun v =>
      if v.val = 0 then 0
      else if v.val = 1 then ω e0
      else ω e0 + ω e1
    refine ⟨u, ?_⟩
    funext ⟨e, he⟩
    have he2 : e = 0 ∨ e = 1 := by change e < 2 at he; omega
    rcases he2 with rfl | rfl
    · change ω e0 - 0 = ω e0; grind
    · change (ω e0 + ω e1) - ω e0 = ω e1; grind

/-! ## Part 5 : Anderson Plaquette / Cycle Dual Lower-Bound Certificate (`WP4b`) -/

structure PlaquetteCertTerm where
  weight     : Rat
  localFloor : Rat
  localValue : Rat
  deriving DecidableEq, Repr

def PlaquetteCertTerm.Valid (p : PlaquetteCertTerm) : Prop :=
  (0 : Rat) ≤ p.weight ∧ p.localFloor ≤ p.localValue

def AllPlaquetteTermsValid : List PlaquetteCertTerm → Prop
  | [] => True
  | p :: ps => p.Valid ∧ AllPlaquetteTermsValid ps

def dualLowerBoundRat : List PlaquetteCertTerm → Rat
  | [] => 0
  | p :: ps => p.weight * p.localFloor + dualLowerBoundRat ps

def totalPlaquetteEnergyRat : List PlaquetteCertTerm → Rat
  | [] => 0
  | p :: ps => p.weight * p.localValue + totalPlaquetteEnergyRat ps

theorem plaquette_dual_lower_bound (terms : List PlaquetteCertTerm)
    (hv : AllPlaquetteTermsValid terms) :
    dualLowerBoundRat terms ≤ totalPlaquetteEnergyRat terms := by
  induction terms with
  | nil => simp only [dualLowerBoundRat, totalPlaquetteEnergyRat]; grind
  | cons p ps ih =>
    rcases hv with ⟨⟨hw, hle⟩, hrest⟩
    simp only [dualLowerBoundRat, totalPlaquetteEnergyRat]
    have hdiff : (0 : Rat) ≤ p.weight * (p.localValue - p.localFloor) :=
      Rat.mul_nonneg hw (by grind)
    have htail := ih hrest
    grind

/-- Two-sided certified energy bracket `[E_dual, E_var]` for WP4b fail-closed verification. -/
theorem plaquette_two_sided_bracket
    (terms : List PlaquetteCertTerm) (E_gs E_var : Rat)
    (hv : AllPlaquetteTermsValid terms)
    (h_gs_eq : totalPlaquetteEnergyRat terms = E_gs)
    (h_var_upper : E_gs ≤ E_var) :
    dualLowerBoundRat terms ≤ E_gs ∧
    E_gs ≤ E_var ∧
    E_gs - dualLowerBoundRat terms ≤ E_var - dualLowerBoundRat terms := by
  have hlow := plaquette_dual_lower_bound terms hv
  grind

end DualScaleOptDL.HodgeFrustration
