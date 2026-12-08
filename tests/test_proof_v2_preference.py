import unittest
from rhmath_micro.proof_v2_preference import is_negative,select_train
class PreferenceTest(unittest.TestCase):
    def test_negative(self):
        self.assertTrue(is_negative("exact h","unverified",False,"rfl"))
        for raw,status,cut,ref in [("sorry","unverified",False,"rfl"),("rfl","verified",False,"simp"),("rfl","unverified",True,"simp"),("rfl","unverified",False,"rfl"),("rfl","timeout",False,"simp"),("rfl","rejected",False,"simp")]:
            self.assertFalse(is_negative(raw,status,cut,ref))
    def test_split(self):
        rows=[dict(id=i,topic="t"+str(i%7),partition="train",module_group="m"+str(i),statement_sha256=str(i)) for i in range(156)]
        report={"train_ids":list(range(156))}
        self.assertEqual(len(select_train(rows,[],report,{"dev":[]})),28)
        with self.assertRaises(ValueError):select_train(rows,[],report,{"dev":[rows[0]]})
