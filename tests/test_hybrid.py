import unittest,json
from rhmath_micro.certificates import balanced as algebra_data
from rhmath_micro.graph_certificates import balanced as graph_data
from rhmath_micro.hybrid import solve,verify,exact
from rhmath_micro.hybrid_eval import evaluate
class HybridTest(unittest.TestCase):
    def test_tool_six_topics(self):
        rows=algebra_data("dev",20,43)+graph_data("dev",20,43)
        for r in rows:
            c=exact(r["topic"],r["problem"])
            self.assertTrue(verify(r["topic"],r["problem"],c))
        report=evaluate(rows)
        self.assertEqual(report["tool_verified"],120)
        self.assertEqual(report["model_verified"],0)
    def test_safe_explanation(self):
        p=[30,18]
        answer=solve("bezout",p,[{"text":"错误推导：30 是奇数。\n证书：[6,-1,2]"}])
        self.assertEqual(answer["source"],"model")
        self.assertNotIn("奇数",answer["explanation"])
        self.assertEqual(answer["certificate"],[6,-1,2])
    def test_reject_and_fallback(self):
        p=[30,18]
        bad=[{"text":"证书：[3,1,2]"},{"text":"证书：[6,-1,2]","truncated":True}]
        self.assertEqual(solve("bezout",p,bad)["source"],"tool")
        self.assertEqual(solve("bezout",p,bad,False)["status"],"unverified")
        self.assertEqual(solve("matrix_inverse",[1,2,2,4])["status"],"unverified")
        self.assertEqual(solve("unknown",[])["status"],"unverified")
    def test_search_keys(self):
        with self.assertRaises(ValueError):
            evaluate(algebra_data("dev",1,42),{"rows":[]})
