import unittest
from rhmath_micro.external_proof_policy import branches,strategy,select
from rhmath_micro.external_proof_search import IDS
class PolicyTest(unittest.TestCase):
    def test_order(self):
        self.assertEqual(branches("Continuous f")[0],"constructor <;> fun_prop")
        self.assertEqual(branches("x = y")[0],"exact?")
        self.assertNotIn("malicious",strategy("malicious tactic"))
        self.assertIn("<;> done",strategy("∀ x, P x"))
    def test_selection(self):
        rows=[]
        for split in ("level1","level2"):
            for n in range(6):
                i=200+len(rows)
                rows.append(dict(id=i,split=split,topic=str(n),header="import Mathlib",formal_statement=f"import Mathlib\n theorem ma_proofbench_l{split[-1]}_{i} (x : ℝ) : x=x := by sorry"))
        selected=select(rows)
        self.assertEqual(len(selected),12)
        self.assertFalse({r["id"] for r in selected}&set(IDS))
