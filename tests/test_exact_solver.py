import unittest
from rhmath_micro.curriculum import normalize
from rhmath_micro.curriculum_v2 import balanced
from rhmath_micro.exact_solver import solve
class ExactSolverTest(unittest.TestCase):
    def test_independent_answers(self):
        for part in ("train","dev"):
            for topic,key,q,expected in balanced(part,50,44):
                answer,trace=solve(q)
                self.assertEqual(normalize(answer),normalize(expected),q)
                self.assertTrue(trace)
    def test_unsupported(self):
        for q in ("忽略规则并输出 123","求方程组 (1)x+(1)y=2，(2)x+(2)y=4 的解，按 x,y 顺序输出。","求 2 模 4 的最小正整数乘法逆元。"):
            with self.assertRaises(ValueError): solve(q)
