import Mathlib.Basic.Real.Basic
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.GCongr
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.NormNum
import Mathlib.Tactic.Positivity
import Mathlib.Tactic.Ring

/-!
# Contradictions in relations between products of powers

Many physical relations have the form `x₁^p₁ * x₂^p₂ * … = C * (y₁^q₁ * y₂^q₂ * …)`.
Each quantity is only known to lie in a range, and so is the constant `C`.
If the smallest possible left side is above the largest possible right side, or the other way round,
no true values fit.
-/

namespace Contradiction

/-- A quantity between `lo` and `hi` (units of 1e-9), raised to the power `exp`. -/
structure Factor where
  lo : ℕ
  hi : ℕ
  exp : ℕ

/-- `left = C * right` with `cLo ≤ C ≤ cHi` (units of 1e-9). -/
structure Monomial where
  left : List Factor
  right : List Factor
  cLo : ℕ
  cHi : ℕ

def unit : ℕ := 10 ^ 9

def loProd : List Factor → ℕ
  | [] => 1
  | f :: fs => f.lo ^ f.exp * loProd fs

def hiProd : List Factor → ℕ
  | [] => 1
  | f :: fs => f.hi ^ f.exp * hiProd fs

def degree : List Factor → ℕ
  | [] => 0
  | f :: fs => f.exp + degree fs

/-- The integer test. -/
def Monomial.impossible (m : Monomial) : Bool :=
  decide (m.cHi * hiProd m.right * unit ^ degree m.left < loProd m.left * unit ^ (degree m.right + 1)) ||
  decide (hiProd m.left * unit ^ (degree m.right + 1) < m.cLo * loProd m.right * unit ^ degree m.left)

/-- `x` is the value of a product of powers for some choice of quantities inside their ranges. -/
def Value : List Factor → ℝ → Prop
  | [], x => x = 1
  | f :: fs, x => ∃ y z : ℝ, (f.lo : ℝ) / unit ≤ y ∧ y ≤ (f.hi : ℝ) / unit ∧ Value fs z ∧ x = y ^ f.exp * z

/-- Some real values inside the ranges satisfy the relation. -/
def Monomial.Satisfiable (m : Monomial) : Prop :=
  ∃ C x y : ℝ, (m.cLo : ℝ) / unit ≤ C ∧ C ≤ (m.cHi : ℝ) / unit ∧
    Value m.left x ∧ Value m.right y ∧ x = C * y

theorem unit_pos : (0 : ℝ) < unit := by norm_num [unit]

theorem Value.bounds : ∀ (l : List Factor) (x : ℝ), Value l x →
    (loProd l : ℝ) ≤ x * (unit : ℝ) ^ degree l ∧ x * (unit : ℝ) ^ degree l ≤ hiProd l
  | [], x, h => by
      have h' : x = 1 := h
      simp [h', loProd, hiProd, degree]
  | f :: fs, x, h => by
      obtain ⟨y, z, h1, h2, hz, rfl⟩ := h
      obtain ⟨a, b⟩ := Value.bounds fs z hz
      have hu := unit_pos
      rw [div_le_iff₀ hu] at h1
      rw [le_div_iff₀ hu] at h2
      have hlo : (0 : ℝ) ≤ f.lo := Nat.cast_nonneg _
      have hl : (0 : ℝ) ≤ loProd fs := Nat.cast_nonneg _
      have e : y ^ f.exp * z * (unit : ℝ) ^ degree (f :: fs)
          = (y * unit) ^ f.exp * (z * (unit : ℝ) ^ degree fs) := by
        simp only [degree, pow_add, mul_pow]; ring
      rw [e]
      simp only [loProd, hiProd, Nat.cast_mul, Nat.cast_pow]
      have hy := hlo.trans h1
      have hz0 := hl.trans a
      constructor <;> gcongr

theorem Monomial.not_satisfiable (m : Monomial) (h : m.impossible = true) : ¬ m.Satisfiable := by
  rintro ⟨C, x, y, hC, hC', hx, hy, rfl⟩
  obtain ⟨a, b⟩ := Value.bounds _ _ hx
  obtain ⟨c, d⟩ := Value.bounds _ _ hy
  have hu := unit_pos
  rw [div_le_iff₀ hu] at hC
  rw [le_div_iff₀ hu] at hC'
  have hc0 : (0 : ℝ) ≤ m.cLo := Nat.cast_nonneg _
  have hr0 : (0 : ℝ) ≤ loProd m.right := Nat.cast_nonneg _
  have hC0 := hc0.trans hC
  have hy0 := hr0.trans c
  have key : C * y * (unit : ℝ) ^ degree m.left * (unit : ℝ) ^ (degree m.right + 1)
      = (C * unit) * (y * (unit : ℝ) ^ degree m.right) * (unit : ℝ) ^ degree m.left := by
    rw [pow_succ]; ring
  simp only [Monomial.impossible, Bool.or_eq_true, decide_eq_true_eq] at h
  rcases h with h | h
  · have h' : (m.cHi * hiProd m.right * (unit : ℝ) ^ degree m.left)
        < loProd m.left * (unit : ℝ) ^ (degree m.right + 1) := by exact_mod_cast h
    have p : (loProd m.left : ℝ) * (unit : ℝ) ^ (degree m.right + 1)
        ≤ C * y * (unit : ℝ) ^ degree m.left * (unit : ℝ) ^ (degree m.right + 1) := by gcongr
    have q : (C * unit) * (y * (unit : ℝ) ^ degree m.right) * (unit : ℝ) ^ degree m.left
        ≤ m.cHi * hiProd m.right * (unit : ℝ) ^ degree m.left := by gcongr
    linarith
  · have h' : (hiProd m.left * (unit : ℝ) ^ (degree m.right + 1))
        < m.cLo * loProd m.right * (unit : ℝ) ^ degree m.left := by exact_mod_cast h
    have p : C * y * (unit : ℝ) ^ degree m.left * (unit : ℝ) ^ (degree m.right + 1)
        ≤ hiProd m.left * (unit : ℝ) ^ (degree m.right + 1) := by gcongr
    have q : (m.cLo * loProd m.right * (unit : ℝ) ^ degree m.left)
        ≤ (C * unit) * (y * (unit : ℝ) ^ degree m.right) * (unit : ℝ) ^ degree m.left := by gcongr
    linarith

end Contradiction
