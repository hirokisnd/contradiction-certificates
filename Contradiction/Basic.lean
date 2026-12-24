import Mathlib.Basic.Real.Basic
import Mathlib.Tactic.Positivity
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.GCongr
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.NormNum
import Mathlib.Tactic.Ring

/-!
# Records whose reported numbers cannot all be right

A solar cell measured under light of intensity `P` (mW/cm²) satisfies `100 * Voc * Jsc * FF = P * PCE`
(Voc in V, Jsc in mA/cm², FF as a fraction, PCE in %). This is the definition of PCE and FF.

A `Record` stores a range for each reported number. If the smallest possible left side is above the largest
possible right side, or the other way round, no true values fit the record.
-/

namespace Contradiction

/-- Bounds in units of 1e-15. -/
structure Record where
  vLo : ℕ
  vHi : ℕ
  jLo : ℕ
  jHi : ℕ
  fLo : ℕ
  fHi : ℕ
  eLo : ℕ
  eHi : ℕ
  p : ℕ

/-- One unit is 1 / scale. -/
def scale : ℕ := 10 ^ 15

/-- The integer test. -/
def Record.impossible (r : Record) : Bool :=
  decide (r.p * r.eHi * scale < 100 * r.vLo * r.jLo * r.fLo) ||
  decide (100 * r.vHi * r.jHi * r.fHi < r.p * r.eLo * scale)

/-- `x` lies between `lo` and `hi`, both in units of 1 / scale. -/
def Within (lo hi : ℕ) (x : ℝ) : Prop := (lo : ℝ) / scale ≤ x ∧ x ≤ (hi : ℝ) / scale

/-- Some real values inside the ranges satisfy the efficiency relation. -/
def Record.Satisfiable (r : Record) : Prop :=
  ∃ V J F E : ℝ, Within r.vLo r.vHi V ∧ Within r.jLo r.jHi J ∧ Within r.fLo r.fHi F ∧
    Within r.eLo r.eHi E ∧ 100 * V * J * F = (r.p : ℝ) / scale * E

theorem Record.not_satisfiable (r : Record) (h : r.impossible = true) : ¬ r.Satisfiable := by
  rintro ⟨V, J, F, E, ⟨hV, hV'⟩, ⟨hJ, hJ'⟩, ⟨hF, hF'⟩, ⟨hE, hE'⟩, heq⟩
  have hs : (0 : ℝ) < scale := by norm_num [scale]
  rw [div_le_iff₀ hs] at hV hJ hF hE
  rw [le_div_iff₀ hs] at hV' hJ' hF' hE'
  -- the same relation in integer units
  have key : 100 * (V * scale) * (J * scale) * (F * scale) = r.p * (E * scale) * scale := by
    have : 100 * (V * scale) * (J * scale) * (F * scale)
        = (100 * V * J * F) * (scale : ℝ) ^ 3 := by ring
    rw [this, heq]
    have hne := hs.ne'
    field_simp
  have hv0 : (0 : ℝ) ≤ r.vLo := Nat.cast_nonneg _
  have hj0 : (0 : ℝ) ≤ r.jLo := Nat.cast_nonneg _
  have hf0 : (0 : ℝ) ≤ r.fLo := Nat.cast_nonneg _
  have hp0 : (0 : ℝ) ≤ r.p := Nat.cast_nonneg _
  have hV0 := hv0.trans hV
  have hJ0 := hj0.trans hJ
  have hF0 := hf0.trans hF
  simp only [Record.impossible, Bool.or_eq_true, decide_eq_true_eq] at h
  rcases h with h | h
  · have h' : (r.p * r.eHi * scale : ℝ) < 100 * r.vLo * r.jLo * r.fLo := by exact_mod_cast h
    have a : (100 * r.vLo * r.jLo * r.fLo : ℝ)
        ≤ 100 * (V * scale) * (J * scale) * (F * scale) := by gcongr
    have b : (r.p * (E * scale) * scale : ℝ) ≤ r.p * r.eHi * scale := by gcongr
    linarith
  · have h' : (100 * r.vHi * r.jHi * r.fHi : ℝ) < r.p * r.eLo * scale := by exact_mod_cast h
    have a : 100 * (V * scale) * (J * scale) * (F * scale)
        ≤ (100 * r.vHi * r.jHi * r.fHi : ℝ) := by gcongr
    have b : (r.p * r.eLo * scale : ℝ) ≤ r.p * (E * scale) * scale := by gcongr
    linarith

end Contradiction
