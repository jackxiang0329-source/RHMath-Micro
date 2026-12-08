import unittest
from rhmath_micro.external_proof_diagnostics import replace_proof,classify,STRATEGIES
class DiagnosticsTest(unittest.TestCase):
    def test_fixed_goal(self):
        r=dict(split="level1",header="import Mathlib",formal_statement="import Mathlib\n\ntheorem ma_proofbench_l1_00 (x : ℝ) : x=x := by\n  sorry")
        n,c=replace_proof(r,"decompose")
        self.assertIn("(x : ℝ) : x=x",c)
        self.assertIn(STRATEGIES["decompose"],c)
        self.assertNotIn("sorry",c)
        with self.assertRaises(ValueError):replace_proof(r,"arbitrary")
    def test_reason(self):
        self.assertEqual(classify("unknown identifier x",1),"parse_or_elaboration")
        self.assertEqual(classify("unsolved goals",1),"proof_search_failure")
        self.assertEqual(classify("maximum heartbeats exceeded",1),"resource_bound")
