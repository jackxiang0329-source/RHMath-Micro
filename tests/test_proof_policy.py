import unittest
from rhmath_micro.proof_search import DEFAULT_ORDER
from rhmath_micro.proof_policy import rank,compare_policy
class ProofPolicyTests(unittest.TestCase):
    def test_rank(self):
        scores={k:0. for k in DEFAULT_ORDER}
        self.assertEqual(rank(scores),list(DEFAULT_ORDER))
        scores["mul_nonneg"]=2.
        self.assertEqual(rank(scores)[0],"mul_nonneg")
        with self.assertRaises(ValueError):rank({"unknown":1})
    def test_equal_budget(self):
        scores={k:0. for k in DEFAULT_ORDER};scores["mul_nonneg"]=2.
        def check(task,sid):return dict(strategy=sid,accepted=sid=="mul_nonneg")
        r=compare_policy("P05",scores,3,check)
        self.assertEqual(r["baseline"]["status"],"unverified")
        self.assertEqual(len(r["baseline"]["attempts"]),3)
        self.assertEqual(r["ranked"]["status"],"kernel_verified")
        self.assertEqual(len(r["ranked"]["attempts"]),1)
