import unittest
from rhmath_micro.academic_polynomial_proof import solve,parse
from rhmath_micro.solve import solve_request
class PolynomialProofTest(unittest.TestCase):
    def test_identity(self):
        r=solve("polynomial_identity",dict(left="(x*y+z*w)^2+(x*w-y*z)^2",right="(x^2+z^2)*(y^2+w^2)"))
        self.assertEqual(r["status"],"verified")
    def test_quadratic(self):
        for expr in ("x^2-2*x*y+y^2","2*x^2+2*x*y+y^2-2*x+1","x^2+y^2+z^2","0","(x-1)^2"):
            r=solve("quadratic_nonnegative",dict(expr=expr))
            self.assertTrue(all(r["checks"].values()),expr)
        for expr in ("x*y","x^2-1","x^2+2*x","-1","x^4"):
            self.assertEqual(solve_request(dict(operation="quadratic_nonnegative",parameters=dict(expr=expr)))["status"],"unverified")
    def test_conditional_certificate(self):
        p=dict(goal="x*y+(x-y)^2",nonnegative=["x","y"],equalities=["x-y"],squares=[[1,"x-y"]],weighted=[[0,1,"1"]],ideal=[[0,"1"]])
        # x*y is not x+(x-y); wrong certificate must fail.
        with self.assertRaises(ValueError):solve("polynomial_nonnegative_certificate",p)
        p=dict(goal="x*y^2+(x-y)^2+z*(x+y-1)",nonnegative=["x"],equalities=["x+y-1"],squares=[[1,"x-y"]],weighted=[[0,1,"y"]],ideal=[[0,"z"]])
        r=solve("polynomial_nonnegative_certificate",p)
        self.assertEqual(r["status"],"verified")
        self.assertEqual(len(r["assumptions_latex"]),2)
        p["weighted"]=[[0,-1,"y"]]
        with self.assertRaises(ValueError):solve("polynomial_nonnegative_certificate",p)
    def test_input_reject(self):
        for expr in ("__import__('os')","x/(x-y)","x**100","x**y","a","sin(x)","[x]"):
            with self.assertRaises((ValueError,SyntaxError)):parse(expr)
    def test_cauchy(self):
        r=solve_request(dict(operation="polynomial_nonnegative_certificate",parameters=dict(goal="(x^2+y^2)*(z^2+w^2)-(x*z+y*w)^2",nonnegative=[],equalities=[],squares=[[1,"x*w-y*z"]],weighted=[],ideal=[])))
        self.assertEqual(r["status"],"verified")
