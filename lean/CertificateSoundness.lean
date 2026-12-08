import Lean

/- 独立证明：整数线性组合可被任意公共因子整除。 -/
theorem common_dvd_combination (a b d s t : Int)
    (ha : d ∣ a) (hb : d ∣ b) : d ∣ a*s+b*t := by
  obtain ⟨u, hu⟩ := ha
  obtain ⟨v, hv⟩ := hb
  refine ⟨u*s+v*t, ?_⟩
  rw [hu, hv, Int.mul_add, Int.mul_assoc, Int.mul_assoc]

theorem bezout_common_dvd (a b g s t d : Int)
    (h : a*s+b*t = g) (ha : d ∣ a) (hb : d ∣ b) : d ∣ g := by
  rw [← h]
  exact common_dvd_combination a b d s t ha hb

theorem potential_two_edges (du dv dw w1 w2 : Int)
    (h1 : dv-du ≤ w1) (h2 : dw-dv ≤ w2) : dw-du ≤ w1+w2 := by
  omega

/- 核心 Lean 4.19 无 List.Forall₂；显式定义逐项关系。 -/
inductive PointwiseLE : List Int → List Int → Prop where
  | nil : PointwiseLE [] []
  | cons {x y : Int} {xs ys : List Int} :
      x ≤ y → PointwiseLE xs ys → PointwiseLE (x :: xs) (y :: ys)

theorem sum_bound (xs ys : List Int) (h : PointwiseLE xs ys) :
    xs.sum ≤ ys.sum := by
  induction h with
  | nil => simp
  | cons hxy hrest ih =>
    simp only [List.sum_cons]
    omega

#print axioms common_dvd_combination
#print axioms bezout_common_dvd
#print axioms potential_two_edges
#print axioms sum_bound
