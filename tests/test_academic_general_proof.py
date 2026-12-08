import unittest
from rhmath_micro.solve import solve_request
class GeneralProofTest(unittest.TestCase):
    def check(self,expr):
        r=solve_request(dict(operation="global_polynomial_nonnegative",parameters=dict(expr=expr)))
        self.assertEqual(r["status"],"verified",(expr,r))
        self.assertTrue(all(r["checks"].values()))
    def test_univariate(self):
        for f in ("x^8+x^2+1","(x^2-2)^2*(x^2+1)","x^6-2*x^4+x^2","0","3","x^4-3*x^2+3"):
            self.check(f)
    def test_multivariate(self):
        for f in ("(x-y)^2*(x^2+y^2+1)","(x*y-z)^2","(x^2+y^2)*(z^2+1)","(x+y)^2*(x-y)^2"):
            self.check(f)
    def test_reject(self):
        for f in ("x^3","x^4-1","-1","x*y","x^2-2","x^4-3*x^2+1"):
            r=solve_request(dict(operation="global_polynomial_nonnegative",parameters=dict(expr=f)))
            self.assertEqual(r["status"],"unverified",(f,r))
    def test_text(self):
        for q in ("证明对任意实数 x^8+x^2+1>=0","证明 (x-y)^2*(x^2+y^2+1)≥0"):
            self.assertEqual(solve_request(dict(question=q))["status"],"verified")
