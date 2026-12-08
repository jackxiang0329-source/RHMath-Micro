import unittest
from unittest.mock import patch
from rhmath_micro.solve import solve_request
class UnifiedTest(unittest.TestCase):
    def test_routes(self):
        r=solve_request({"question":"求 x^2 在 [0,1] 上的定积分"})
        self.assertEqual(r["route"],"academic_text_tool");self.assertEqual(r["answer"],"1/3")
        r=solve_request({"question":"求 48 和 18 的最大公约数。"})
        self.assertEqual(r["route"],"certificate_or_basic_tool");self.assertEqual(r["certificate"][0],6)
        r=solve_request({"operation":"rational_residue","parameters":{"numerator":"1","denominator":"x*(x-1)^2","point":1}})
        self.assertEqual(r["route"],"structured_tool");self.assertEqual(r["answer"],"-1")
        self.assertEqual(solve_request({"operation":"exec","parameters":{}})["status"],"unverified")
    def test_retrieval_not_answer(self):
        with patch("rhmath_micro.knowledge_index.search",return_value=[{"excerpt":"参考定义"}]):
            r=solve_request({"question":"证明 Hilbert 空间中某定理"},"fixture")
            self.assertEqual(r["route"],"retrieval_only")
            self.assertEqual(r["status"],"unverified")
            self.assertIsNone(r["source"])
            self.assertNotIn("answer",r)
    def test_invalid(self):
        for req in ([],{"operation":[],"parameters":{}},{"question":""},{"question":"求 x**100 在 [0,1] 上的定积分"},{"question":"求 x^2 的 2 阶导数。另求 x 的导数"}):
            self.assertEqual(solve_request(req)["status"],"unverified")
