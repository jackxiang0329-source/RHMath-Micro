import unittest
from rhmath_micro.assumption_adapt import dataset,aggregate
class AssumptionAdaptTest(unittest.TestCase):
    def test_dataset(self):
        d=dataset();self.assertEqual([len(d[k]) for k in ("train","dev","transfer")],[96,12,6])
        self.assertFalse({r["topic"] for r in d["train"]}&{r["topic"] for r in d["transfer"]})
    def test_pair_metrics(self):
        def r(p,truth,ok):return dict(pair_id=p,reference_holds=truth,format_ok=True,condition_correct=ok,evidence_correct=ok,all_correct=ok,truncated=False,seconds=1,tokens=3)
        rows=[r("a",True,True),r("a",False,False),r("b",True,True),r("b",False,True)]
        a=aggregate(rows);self.assertEqual(a["all_correct"],3);self.assertEqual(a["both_correct"],1);self.assertEqual(a["true_condition_correct"],2);self.assertEqual(a["false_condition_correct"],1)
        with self.assertRaises(ValueError):aggregate(rows[:-1])
