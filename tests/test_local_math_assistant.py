import unittest
from unittest.mock import Mock
from rhmath_micro.local_math_assistant import assist
class LocalAssistantTests(unittest.TestCase):
    def test_direct_no_model(self):
        p=Mock(side_effect=AssertionError("should not call model"))
        r=assist("求 x^2 在 [0,1] 上的定积分",p)
        self.assertEqual(r["answer"],"1/3")
        self.assertFalse(r["model_called"]);p.assert_not_called()
    def test_candidate_only(self):
        p=Mock(return_value=('{"operation":"linear_system","parameters":{"matrix":[[1]],"rhs":[2]}}',False))
        r=assist("这是一个待理解的方程",p)
        self.assertEqual(r["status"],"candidate_only")
        self.assertFalse(r["semantic_verified"])
        self.assertEqual(r["tool_result"]["answer"],"Matrix([[2]])")
        p.assert_called_once_with("这是一个待理解的方程")
    def test_failure_and_no_model(self):
        for p in (Mock(side_effect=OSError("missing")),Mock(return_value=("{}",False)),None):
            r=assist("证明一般 Banach 空间定理",p)
            self.assertEqual(r["status"],"unverified")
        self.assertFalse(assist("",Mock())["model_called"])
