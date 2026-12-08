import unittest
from rhmath_micro.routing import route,answer
from rhmath_micro.certificates import balanced
from rhmath_micro.graph_certificates import balanced as graphs
from rhmath_micro.hybrid import verify
class RoutingTests(unittest.TestCase):
    def test_generated_text_only(self):
        rows=balanced("dev",15,52)+graphs("dev",15,52)
        for r in rows:
            result=answer(r["question"])
            self.assertEqual(result["source"],"tool",r["question"])
            self.assertEqual(result["topic"],r["topic"])
            self.assertTrue(verify(r["topic"],r["problem"],result["certificate"]))
    def test_rephrased(self):
        self.assertEqual(answer("求 ３０ 和 １８ 的最大公约数。")["certificate"][0],6)
        self.assertEqual(answer("求矩阵 A=[[2,1],[3,2]] 的逆矩阵。")["certificate"],[1,[2,-1,-3,2]])
        self.assertEqual(answer("升幂系数 P=[1,2,3,4,5,6], D=[1,0,1]; 求商和余数。")["source"],"tool")
        self.assertEqual(answer("计算有理数 (1/2)+(1/3)。")["answer"],"5/6")
    def test_reject_ambiguous(self):
        for q in ("证明黎曼猜想","求 gcd(30,18),并给出整数 s,t 使 30s+19t=gcd。","求矩阵 A=[[1,2],[2,4]] 的逆矩阵。","求 30 和 18 的最大公约数。另求 2+2","求矩阵 A=[[true,1],[2,3]] 的逆矩阵。"):
            self.assertEqual(answer(q)["status"],"unverified",q)
