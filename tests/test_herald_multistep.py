import unittest
from rhmath_micro.herald_multistep import allowed,prepare_multi,lean_source
class MultiTest(unittest.TestCase):
    def test_grammar(self):
        self.assertTrue(allowed("intro h\nexact h"))
        self.assertTrue(allowed("constructor\n· exact h\n· exact h"))
        for x in ("rfl","intro h\nexact (by rfl)","intro h\n#eval 1","intro h\nsorry","intro h\n  run_tac x","intro h\nexact h; rfl"):
            self.assertFalse(allowed(x),x)
    def test_source(self):
        r=dict(id=1,name="fixture",formal_theorem="theorem fixture (P : Prop) : P → P := by sorry",formal_proof="theorem fixture (P : Prop) : P → P := by\n  intro h\n  exact h",informal_theorem="A synthetic test goal",informal_proof="Synthetic proof text used only for the test, not a training item. "*3,header="import Mathlib.Analysis.Normed.Group.Basic")
        a=prepare_multi(r);self.assertIsNotNone(a)
        self.assertIn("theorem rh_multi_checked (P : Prop) : P → P := by\n  intro h\n  exact h",lean_source(a,a["proof"]))
        with self.assertRaises(ValueError):lean_source(a,"intro h\nexact fixture h")
