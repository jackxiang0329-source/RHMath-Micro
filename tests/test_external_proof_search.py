import unittest
from rhmath_micro.external_proof_search import source,accepted
class ExternalProofSearchTest(unittest.TestCase):
    def test_source(self):
        r=dict(split="level1",header="import Mathlib",formal_statement="import Mathlib\n\ntheorem ma_proofbench_l1_00 (x : ℝ) : x=x := by\n  sorry")
        name,code=source(r)
        self.assertNotIn("sorry",code)
        self.assertIn("#print axioms "+name,code)
        for extra in ("axiom evil : False\n","set_option maxHeartbeats 0\n","def f := 1\n"):
            with self.assertRaises(ValueError):source(dict(r,formal_statement=r["formal_statement"].replace("theorem",extra+"theorem")))
        with self.assertRaises(ValueError):source(dict(r,header="import Mathlib\nopen Foo"))
    def test_axioms(self):
        self.assertTrue(accepted("x","'x' depends on axioms: [propext, Quot.sound]",0))
        self.assertTrue(accepted("x","'x' does not depend on any axioms",0))
        self.assertFalse(accepted("x","'x' depends on axioms: [sorryAx]",0))
        self.assertFalse(accepted("x","'x' depends on axioms: [fake]",0))
        self.assertFalse(accepted("x","'x' does not depend on any axioms",1))
