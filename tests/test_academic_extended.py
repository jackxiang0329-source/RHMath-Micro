import unittest
from rhmath_micro.academic_extended import solve
from rhmath_micro.solve import solve_request
class ExtendedTests(unittest.TestCase):
    def test_integrals(self):
        for p,expected in [
            (dict(numerator="1",denominator="1+x^2",a=0,b=1),"pi/4"),
            (dict(numerator="1",denominator="x",a=-2,b=-1),"-log(2)"),
            (dict(numerator="1",denominator="(x+1)^2",a=0,b=1),"1/2"),
            (dict(numerator="1",denominator="x^2+1",a=1,b=0),"-pi/4")]:
            self.assertEqual(solve("rational_integral",p)["answer"],expected)
        for den in ("x","x^2-1","(x-1)^2"):
            with self.assertRaises(ValueError):solve("rational_integral",dict(numerator=den,denominator=den,a=-1,b=2))
    def test_extrema(self):
        self.assertEqual(solve("polynomial_extrema",dict(expr="x^3-3*x",a=-2,b=2))["answer"],"((-2, 1), -2, (-1, 2), 2)")
        with self.assertRaises(ValueError):solve("polynomial_extrema",dict(expr="x^3-2*x",a=0,b=2))
    def test_nullspace(self):
        r=solve("matrix_nullspace",dict(matrix=[[1,2,3],[2,4,6]]))
        self.assertEqual(r["answer"],"(1, 2, Matrix([[-2, -3], [1, 0], [0, 1]]))")
        self.assertTrue(all(r["checks"].values()))
    def test_recurrence_moments(self):
        self.assertEqual(solve("linear_recurrence",dict(coefficients=[1,1],initial=[0,1],n=20))["answer"],"6765")
        self.assertEqual(solve("discrete_moments",dict(values=[0,1,2],probabilities=["1/4","1/2","1/4"]))["answer"],"(1, 1/2)")
    def test_high_text(self):
        cases=[
          ("求有理函数 1 除以 (x-1)^2*x 在 x=1 处的留数","-1"),
          ("求有理函数 1 除以 1+x^2 在 [0,1] 上的定积分","pi/4"),
          ("求 x^3-3*x 在 [-2,2] 上的最大值和最小值","((-2, 1), -2, (-1, 2), 2)"),
          ("解初值问题 y''+(-3)*y'+(2)*y=0, y(0)=2, y'(0)=3","exp(2*x) + exp(x)"),
          ('已知先验概率 ["1/3","2/3"], 似然概率 ["1/2","1/4"], 求后验概率',"Matrix([[1/2], [1/2]])"),
          ('求转移矩阵 [["1/2","1/2",0],[0,"1/2","1/2"],[0,0,1]] 到状态 2 的首次到达期望时间(状态从0编号)',"Matrix([[4], [2], [0]])"),
          ("已知线性递推系数 [1,1], 从0开始的初值 [0,1], 求 a_20","6765"),
          ('离散随机变量取值 [0,1,2], 对应概率 ["1/4","1/2","1/4"], 求期望和方差',"(1, 1/2)"),
        ]
        for question,expected in cases:
            r=solve_request(dict(question=question))
            self.assertEqual(r.get("answer"),expected,(question,r))
        for q in ("求有理函数 1 除以 x 在 [-1,1] 上的定积分","求有理函数 1 除以 x 在 [1,2] 上的定积分。另求导数"):
            self.assertEqual(solve_request(dict(question=q))["status"],"unverified")
