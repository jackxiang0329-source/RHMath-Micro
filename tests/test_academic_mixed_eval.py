import unittest
from rhmath_micro.academic_mixed_eval import run
class MixedEvalTest(unittest.TestCase):
    def test_reference_cases(self):
        r=run()
        for x in r["rows"]:self.assertTrue(x["correct"],x)
        self.assertEqual(r["negative_rejected"],r["negative_total"])
