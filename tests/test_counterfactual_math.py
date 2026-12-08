import unittest
from rhmath_micro.counterfactual_math_data import pair,dataset,FAMILIES
from rhmath_micro.counterfactual_math import pair_metrics
class CounterfactualMathTest(unittest.TestCase):
    def test_course(self):
        train,dev,retention=dataset()
        self.assertEqual((len(train),len(dev),len(retention)),(24,6,3))
        for f in FAMILIES:
            for k in range(2,21):
                a,b=pair(f,k)
                self.assertNotEqual(a.answer,b.answer)
                self.assertEqual(a.level,b.level)
        self.assertEqual([sum(p[0].level==d for p in dev) for d in ("school","university","graduate")],[2,2,2])
    def test_both_required(self):
        p=pair("absolute-domain",3)
        rows=[dict(key=c.key,correct=True,answer_correct=True,parsed=c.answer) for c in p]
        self.assertEqual(pair_metrics(rows,[p])["both_complete_correct"],1)
        rows[1].update(correct=False,answer_correct=False,parsed=rows[0]["parsed"])
        self.assertEqual(pair_metrics(rows,[p])["both_complete_correct"],0)
        self.assertEqual(pair_metrics(rows,[p])["same_parsed_answer"],1)
        with self.assertRaises(ValueError):pair_metrics(rows[:1],[p])
