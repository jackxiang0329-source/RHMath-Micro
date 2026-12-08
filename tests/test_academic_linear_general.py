import unittest
from rhmath_micro.solve import solve_request
class GeneralLinearTest(unittest.TestCase):
    def test_affine(self):
        r=solve_request(dict(operation="linear_equations",parameters=dict(equations=["x+2*y-z=3","2*x+4*y-2*z=6"],variables=["x","y","z"])))
        self.assertEqual(r["solution_kind"],"affine")
        self.assertEqual(r["rank"],1);self.assertEqual(r["nullity"],2)
        self.assertEqual(r["answer"],"(Matrix([[3], [0], [0]]), Matrix([[-2, 1], [1, 0], [0, 1]]))")
    def test_inconsistent(self):
        r=solve_request(dict(operation="affine_linear_system",parameters=dict(matrix=[[1,2],[2,4]],rhs=[1,3])))
        self.assertEqual(r["solution_kind"],"inconsistent")
        self.assertTrue(all(r["checks"].values()))
    def test_unique(self):
        r=solve_request(dict(question="解关于 x,y 的线性方程组：x+y=3；x-y=1；2*x=4"))
        self.assertEqual(r["solution_kind"],"unique")
        self.assertEqual(r["nullity"],0)
    def test_all_real(self):
        r=solve_request(dict(operation="linear_equations",parameters=dict(equations=["0=0"],variables=["x","y"])))
        self.assertEqual(r["solution_kind"],"affine")
        self.assertEqual(r["nullity"],2)
    def test_reject(self):
        for equations in (["x*y=1"],["x+z=2"],["x/y=1"],["x=1=2"]):
            r=solve_request(dict(operation="linear_equations",parameters=dict(equations=equations,variables=["x","y"])))
            self.assertEqual(r["status"],"unverified")
