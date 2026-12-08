import unittest
from rhmath_micro.quant_math_data import extended
from rhmath_micro.quant_precision import compare
class QuantPrecisionTest(unittest.TestCase):
    def test_data(self):
        rows=extended();self.assertEqual(len(rows),18)
        self.assertEqual({d:sum(c.level==d for c in rows) for d in ("school","university","graduate")},{"school":6,"university":6,"graduate":6})
        self.assertEqual({c.key:c.answer for c in rows if c.key.startswith("quant-")}["quant-condexp-1"],"11/36")
    def test_reject_lost_answer_even_when_fast(self):
        def row(correct,seconds):
            return dict(key="a",domain="school",correct=correct,answer_correct=correct,complete=True,seconds=seconds,
                decode_seconds=seconds,ttft_seconds=.1,tokens=10)
        r=compare(dict(f16=[row(True,10)],q4=[row(False,2)],q5=[row(True,3)],q8=[row(True,5)]),["a"])
        self.assertEqual(r["comparisons"]["q4"]["gate"]["decision"],"reject_regression")
        self.assertEqual(r["development_candidate"],"q5")
        self.assertEqual(r["promotion"],"not_approved")
    def test_no_positive_gain(self):
        r=dict(key="a",domain="school",correct=False,answer_correct=False,complete=True,seconds=1,decode_seconds=1,ttft_seconds=.1,tokens=10)
        self.assertIsNone(compare({k:[r] for k in ("f16","q4","q5","q8")},["a"])["development_candidate"])
