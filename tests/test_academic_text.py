import unittest
from rhmath_micro.academic_eval import run
from rhmath_micro.academic_text import answer
class AcademicTextTests(unittest.TestCase):
    def test_reference_cases(self):
        r=run()
        for row in r["rows"]:self.assertTrue(row["correct"],row)
        self.assertEqual(r["negative_rejected"],r["negative_total"])
    def test_fullwidth_and_no_extra_question(self):
        self.assertEqual(answer("求 ｘ＾２ 在 ［０，１］ 上的定积分。")["answer"],"1/3")
        self.assertEqual(answer("求 x^2 的 2 阶导数。另求 x 的导数")["status"],"unverified")
