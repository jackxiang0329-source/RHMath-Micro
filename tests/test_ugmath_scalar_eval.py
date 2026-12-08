import unittest
from rhmath_micro.ugmath_scalar_eval import variants,aggregate
class UGMathTest(unittest.TestCase):
    def test_variants(self):
        r={}
        for i in (1,2,3):
            r.update({f"problem_v{i}":f"Original synthetic fixture number {i}: [ANS]",f"answer_v{i}":[str(i)],f"answer_type_v{i}":["NV"]})
        self.assertEqual(len(variants(r)),3)
        r["answer_type_v2"]=["EX"];self.assertIsNone(variants(r))
    def test_aggregate(self):
        rows=[dict(key=k,correct=(k=="a" or i==1),truncated=False,tokens=3,seconds=1) for k in ("a","b") for i in (1,2,3)]
        m=aggregate(rows)
        self.assertEqual(m["correct"],4);self.assertEqual(m["all_three_correct"],1)
