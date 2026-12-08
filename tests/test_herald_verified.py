import unittest
from rhmath_micro.herald_verified import prepare,proof_allowed,lean_source,context,select
class HeraldVerificationTest(unittest.TestCase):
    def fixture(self):
        return dict(id=1,name="fixture",formal_theorem="theorem fixture (x : ℝ) : x=x := by sorry",informal_theorem="A test theorem",formal_proof="theorem fixture (x : ℝ) : x=x := by rfl",informal_proof="A sufficiently long fixture for the text review. "*4,header="import Mathlib.Analysis.Normed.Group.Basic")
    def test_rename(self):
        r=prepare(self.fixture());self.assertIsNotNone(r)
        code=lean_source(r,"rfl")
        self.assertIn("theorem rh_herald_checked (x : ℝ) : x=x",code)
        self.assertNotIn("theorem fixture",code)
        self.assertNotIn("sorry",code)
        with self.assertRaises(ValueError):lean_source(r,"exact fixture x")
    def test_reject(self):
        for x in ("sorry","exact (by rfl)","run_tac evil","rfl\n#eval 1","simp; rfl","exact \"abc\""):
            self.assertFalse(proof_allowed(x))
        self.assertTrue(proof_allowed("rw [← Nat.add_comm]"))
        r=prepare(dict(self.fixture(),header="import Mathlib.Analysis.Basic\nopen Real\nvariable {α : Type*}"))
        self.assertIsNotNone(r)
        self.assertIn("variable {α : Type*}",lean_source(r,"rfl"))
        self.assertIsNone(prepare(dict(self.fixture(),header="import Mathlib.Analysis.Basic\nset_option maxHeartbeats 0")))
        self.assertIsNone(prepare(dict(self.fixture(),header="import Mathlib.Analysis.Basic\nvariable (x : Nat := by sorry)")))
        rows,rejected=select([self.fixture(),dict(self.fixture(),header="import Mathlib.Analysis.Basic\n#eval 1")])
        self.assertEqual(len(rows),1)
        self.assertEqual(rejected["header"],1)
