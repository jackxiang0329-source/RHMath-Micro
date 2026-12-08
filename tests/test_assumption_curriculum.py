import unittest
from rhmath_micro.assumption_curriculum import make,generate,score,TOPICS
class AssumptionTest(unittest.TestCase):
    def test_pairs(self):
        for t in TOPICS:
            for k in (2,3,20):
                a,b=make(t,k,True),make(t,k,False)
                self.assertEqual(a["pair_id"],b["pair_id"])
                self.assertNotEqual(a["question"],b["question"])
                self.assertTrue(a["reference"]["holds"]);self.assertFalse(b["reference"]["holds"])
                self.assertTrue(score(a["target"],a["reference"])["all_correct"])
                self.assertTrue(score(b["target"],b["reference"])["all_correct"])
    def test_split(self):
        a=generate("train",8);b=generate("dev",2)
        for field in ("key","pair_id","question"):
            self.assertFalse({r[field] for r in a}&{r[field] for r in b})
        self.assertEqual(len(a),66);self.assertEqual(len(b),20)
    def test_scoring(self):
        ref={"holds":True,"evidence":"1/2"}
        self.assertTrue(score('结论：{"holds":true,"evidence":"2/4"}',ref)["all_correct"])
        self.assertFalse(score('结论：{"holds":true,"evidence":"2/4"}',ref,True)["all_correct"])
        self.assertFalse(score('结论：{"holds":true,"holds":false,"evidence":"1/2"}',ref)["format_ok"])
        self.assertFalse(score('结论：{"holds":1,"evidence":"1/2"}',ref)["format_ok"])
        self.assertTrue(score('结论：{"holds":false,"evidence":"1/2"}',ref)["evidence_correct"])
