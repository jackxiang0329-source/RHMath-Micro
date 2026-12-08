import Lean

/- 独立证明：整数线性组合可被任意公共因子整除。
   不使用模型生成代码，不引入额外公理或 sorry。 -/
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

/- 势函数沿两条连续边的下界；用于最短路证书局部合成。 -/
theorem potential_two_edges (du dv dw w1 w2 : Int)
    (h1 : dv-du ≤ w1) (h2 : dw-dv ≤ w2) : dw-du ≤ w1+w2 := by
  omega

/- 更一般的路径下界：每段不等式可沿列表累加。 -/
theorem sum_bound (xs ys : List Int) (h : List.Forall₂ (· ≤ ·) xs ys) :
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
