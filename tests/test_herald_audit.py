import unittest
from rhmath_micro.herald_audit import inspect_row,audit
class HeraldAuditTest(unittest.TestCase):
    def row(self):
        return dict(id=1,name="fixture",formal_theorem="theorem fixture (x : ℝ) : x=x := by sorry",informal_theorem="A test theorem",formal_proof="theorem fixture (x : ℝ) : x=x := by rfl",informal_proof="A sufficiently long test string, not a real proof. "*4,header="import Mathlib.Analysis.Normed.Group.Basic")
    def test_metadata(self):
        r=self.row()
        a=audit([r,dict(r,id=2)])
        self.assertEqual(a["candidates"],1)
        self.assertEqual(a["rejected"]["duplicate_statement"],1)
        self.assertEqual(a["admitted_for_training"],0)
        self.assertEqual(a["topic_counts"],{"analysis":1})
        self.assertNotIn("informal_proof",a["review_candidates"]["analysis"][0])
    def test_reject(self):
        for p in ("theorem fixture (x : ℝ) : x=x := by sorry","theorem fixture (x : ℝ) : x=0 := by rfl"):
            self.assertIsNone(inspect_row(dict(self.row(),formal_proof=p))[0])
        self.assertIsNone(inspect_row(dict(self.row(),informal_proof="Unable to analyze"))[0])
