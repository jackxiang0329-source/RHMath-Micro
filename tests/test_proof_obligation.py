import unittest
from rhmath_micro.proof_obligation_data import dataset,make,FAMILIES,TRANSFER
from rhmath_micro.proof_obligation import score

class ProofObligationTests(unittest.TestCase):
    def test_data(self):
        g=dataset();self.assertEqual([len(g[k]) for k in ("train","dev","transfer")],[24,6,6])
        for f in FAMILIES+TRANSFER:
            for k in (2,7,13,29):
                r=make(f,k)
                import json
                self.assertTrue(score(r["proof"]+"\n结论："+json.dumps(r["reference"]),r["reference"],True)["correct"])
        self.assertFalse({r["family"] for r in g["train"]}&{r["family"] for r in g["transfer"]})
    def test_score_requires_all(self):
        ref=["1","2","3"]
        self.assertTrue(score('推导\n结论：["1","4/2","3"]',ref,True)["correct"])
        self.assertEqual(score('结论：["1","9","3"]',ref,True)["fields"],[True,False,True])
        self.assertFalse(score('结论：["1","2","3"]',ref,False)["correct"])
        self.assertFalse(score('结论：["1","2","3"]\n结论：["1","2","3"]',ref,True)["format_ok"])
        self.assertFalse(score('结论：[1,"2","3"]',ref,True)["format_ok"])
