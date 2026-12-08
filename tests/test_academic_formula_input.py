import unittest
from rhmath_micro.solve import solve_request
class FormulaInputTests(unittest.TestCase):
    def test_area(self):
        for expr,a,b,answer in [("x",-1,2,"5/2"),("x^2-1",-2,2,"4"),("0",0,1,"0"),("(x-1)^2",0,2,"2/3")]:
            r=solve_request(dict(operation="polynomial_area",parameters=dict(expr=expr,a=a,b=b)))
            self.assertEqual(r.get("answer"),answer,r)
    def test_formula(self):
        cases=[
          (r"计算 $\int_{0}^{2}(3x^2+1) dx$","10"),
          (r"求 \int_{0}^{1}\frac{1}{1+x^2} dx","pi/4"),
          (r"求 $\int_{0}^{1}2x\,dx$","1"),
          ("对函数 x^2-4，从 x=-2 到 x=2 求其曲线下面积。","32/3"),
          ("求三次函数 2x³+3 在 0 至 2 之间的积分。","14"),
          ("复函数 f(z)=(z+3)/(z-4)^2 在 z=4 的留数是多少？","1"),
          ("求复函数 1/(z*(z-2)^2) 在 z=2 的留数。","-1/4"),
          ("联立求解 3x+y=7 以及 x-y=1，按 x,y 顺序给出解。","Matrix([[2], [1]])"),
          ("解方程组 x+2y=10，3x-y=2，未知量按 x,y 排列。","Matrix([[2], [4]])")
        ]
        for q,a in cases:
            r=solve_request(dict(question=q))
            self.assertEqual(r.get("answer"),a,(q,r))
    def test_rejection(self):
        for q in (r"求 $\int_{0}^{1}x dx",r"求 \int_{-1}^{1}\frac{x}{x} dx","求三次函数 x^2 在 0 至 1 之间的积分。","对函数 x，从 x=2 到 x=0 求其曲线下面积。","求复函数 1/(z-1) 在 z=1 的留数，再证明某定理","联立求解 x*y=1 以及 x-y=0，按 x,y 顺序给出解。"):
            self.assertEqual(solve_request(dict(question=q))["status"],"unverified",q)
