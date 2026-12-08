import Mathlib.Analysis.Normed.Group.Basic
import Mathlib.Analysis.Normed.Module.Basic
import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

/- 教材常见一般命题，非新数学成果。所有陈述及证明均由内核核验。 -/
theorem rh_cauchy_two (a b c d : ℝ) :
    (a*c+b*d)^2 ≤ (a^2+b^2)*(c^2+d^2) := by
  nlinarith [sq_nonneg (a*d-b*c)]

theorem rh_convex_square (x y t : ℝ) (ht : 0 ≤ t) (hu : t ≤ 1) :
    (t*x+(1-t)*y)^2 ≤ t*x^2+(1-t)*y^2 := by
  have h : 0 ≤ t*(1-t)*(x-y)^2 :=
    mul_nonneg (mul_nonneg ht (sub_nonneg.mpr hu)) (sq_nonneg _)
  nlinarith only [h]

theorem rh_young (x y ε : ℝ) (hε : 0 < ε) :
    2*ε*x*y ≤ ε^2*x^2+y^2 := by
  nlinarith [sq_nonneg (ε*x-y)]

theorem rh_reverse_triangle {E : Type*} [SeminormedAddCommGroup E] (x y : E) :
    ‖x‖ - ‖y‖ ≤ ‖x-y‖ := by
  have h := norm_add_le (x-y) y
  rw [sub_add_cancel] at h
  linarith

theorem rh_norm_lipschitz {E : Type*} [SeminormedAddCommGroup E] (x y : E) :
    |‖x‖ - ‖y‖| ≤ ‖x-y‖ := by
  apply abs_le.mpr
  constructor
  · have h := rh_reverse_triangle y x
    rw [norm_sub_rev] at h
    linarith
  · exact rh_reverse_triangle x y

theorem rh_linear_bound {E : Type*} [SeminormedAddCommGroup E]
    [NormedSpace ℝ E] (x y : E) (a b : ℝ) :
    ‖a • x + b • y‖ ≤ |a| * ‖x‖ + |b| * ‖y‖ := by
  calc
    ‖a • x + b • y‖ ≤ ‖a • x‖ + ‖b • y‖ := norm_add_le _ _
    _ = |a| * ‖x‖ + |b| * ‖y‖ := by rw [norm_smul, norm_smul, Real.norm_eq_abs, Real.norm_eq_abs]

theorem rh_hom_kernel_mul {G H : Type*} [Group G] [Group H]
    (f : G →* H) (x y : G) (hx : f x = 1) (hy : f y = 1) :
    f (x*y) = 1 := by
  rw [map_mul, hx, hy, mul_one]

theorem rh_hom_inj {G H : Type*} [Group G] [Group H]
    (f : G →* H) (h : ∀ x, f x = 1 → x = 1) :
    Function.Injective f := by
  intro x y hxy
  have hz : f (x*y⁻¹) = 1 := by rw [map_mul, map_inv, hxy, mul_inv_cancel]
  have he := h (x*y⁻¹) hz
  calc
    x = (x*y⁻¹)*y := by simp [mul_assoc]
    _ = y := by rw [he, one_mul]

#print axioms rh_cauchy_two
#print axioms rh_convex_square
#print axioms rh_young
#print axioms rh_reverse_triangle
#print axioms rh_norm_lipschitz
#print axioms rh_linear_bound
#print axioms rh_hom_kernel_mul
#print axioms rh_hom_inj
