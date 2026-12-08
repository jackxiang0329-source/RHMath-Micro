import unittest
from rhmath_micro.openmath_distill import check,select,qkey
class OpenMathDistillTest(unittest.TestCase):
    def fixture(self):
        return dict(problem="A synthetic fixture problem for the admission test only.",generated_solution="A mathematical fixture text for checking source and exact final answer. "*3+"\nAnswer: 2/4",expected_answer="1/2",problem_source="math")
    def test_admission(self):
        r,why=check(self.fixture());self.assertIsNone(why);self.assertEqual(r["answer"],"1/2")
        self.assertEqual(check(dict(self.fixture(),expected_answer="2"))[1],"answer_mismatch_or_format")
        self.assertEqual(check(dict(self.fixture(),problem_source="math_augmented"))[1],"source")
    def test_isolation(self):
        a=self.fixture();r,s=select([a,a],set());self.assertEqual(sum(len(x) for x in r.values()),1)
        self.assertEqual(s["rejections"]["duplicate_or_blocked"],1)
        r,s=select([a],{qkey(a["problem"])});self.assertEqual(sum(len(x) for x in r.values()),0)
