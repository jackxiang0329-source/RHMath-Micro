import unittest
from rhmath_micro.math_notation import normalize
from rhmath_micro.solve import solve_request
class NotationTest(unittest.TestCase):
    def test_notation(self):
        self.assertEqual(normalize(r"\frac{1}{2}x^{3}+2x"),"((1)/(2))*x**3+2*x")
        self.assertEqual(normalize("3x²−2x+1"),"3*x**2-2*x+1")
        self.assertEqual(normalize(r"\left(x+1\right)(x-1)"),"(x+1)*(x-1)")
    def test_reject(self):
        for expr in (r"\sin{x}",r"\sqrt{x}","x2","1 2","1/2x","x.__class__",r"\frac{x}{1",r"\input{secret}"):
            with self.assertRaises(ValueError):normalize(expr)
    def test_integrated(self):
        r=solve_request(dict(operation="polynomial_integral",parameters=dict(expr=r"\frac{1}{2}x^{2}+2x",a=0,b=2)))
        self.assertEqual(r.get("answer"),"16/3")
        r=solve_request(dict(operation="quadratic_nonnegative",parameters=dict(expr=r"x^2-2xy+y²")))
        self.assertEqual(r["status"],"verified")
        r=solve_request(dict(operation="polynomial_integral",parameters=dict(expr="1/2x",a=0,b=2)))
        self.assertEqual(r["status"],"unverified")
