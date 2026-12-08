import unittest
from rhmath_micro.solve import solve_request
class SignChartTest(unittest.TestCase):
    def runop(self,n,d,rel,expected):
        r=solve_request(dict(operation="rational_inequality",parameters=dict(numerator=n,denominator=d,relation=rel)))
        self.assertEqual(r.get("answer"),expected,r)
        self.assertTrue(all(r["checks"].values()))
        return r
    def test_irrational_roots(self):
        self.runop("x^2-2","1","<=","Interval(-sqrt(2), sqrt(2))")
    def test_rational(self):
        self.runop("x^2-1","x-2",">","Union(Interval.open(-1, 1), Interval.open(2, oo))")
        self.runop("(x-1)^2","1","<=","{1}")
    def test_original_domain(self):
        r=self.runop("x-1","x-1",">=","Union(Interval.open(-oo, 1), Interval.open(1, oo))")
        self.assertTrue(r["critical_points"][0]["excluded"])
        self.runop("0","x-1","<=","Union(Interval.open(-oo, 1), Interval.open(1, oo))")
        self.runop("0","x-1",">","EmptySet")
    def test_text(self):
        r=solve_request(dict(question="求实数域不等式 x^2-2 除以 1 ≤ 0 的解集"))
        self.assertEqual(r.get("answer"),"Interval(-sqrt(2), sqrt(2))")
    def test_invalid(self):
        for n,d,rel in (("x","0",">"),("x^10","1",">"),("x/(x-1)","1",">"),("x","1","==")):
            self.assertEqual(solve_request(dict(operation="rational_inequality",parameters=dict(numerator=n,denominator=d,relation=rel)))["status"],"unverified")
