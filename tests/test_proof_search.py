import unittest
from rhmath_micro.proof_search import source,search,TASKS,STRATEGIES
class ProofSearchTests(unittest.TestCase):
    def test_trusted_only(self):
        for task in TASKS:
            for strategy in STRATEGIES:
                code=source(task,strategy)
                self.assertIn("#print axioms verified_goal",code)
                self.assertNotIn("sorry",code)
        with self.assertRaises(ValueError):source("P01","exact False.elim (by sorry)")
        with self.assertRaises(ValueError):source("P01\naxiom fake : False","omega")
    def test_bounded_search(self):
        seen=[]
        def checker(task,sid):
            seen.append(sid);return dict(strategy=sid,accepted=sid=="simp")
        r=search("P01",["omega","simp","rfl"],2,checker)
        self.assertEqual(r["status"],"kernel_verified")
        self.assertEqual(seen,["omega","simp"])
        self.assertEqual(search("P01",["omega"],1,checker)["status"],"unverified")
        with self.assertRaises(ValueError):search("P01",["omega","omega"],2,checker)
