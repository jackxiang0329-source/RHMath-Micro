import unittest
from rhmath_micro.reasoning_curriculum import generate,TOPICS
class ReasoningCurriculumTests(unittest.TestCase):
    def test_partition(self):
        train=generate("train",16,42);dev=generate("dev",2,20261208)
        self.assertEqual(len(train),128);self.assertEqual(len(dev),16)
        self.assertEqual(train,generate("train",16,42))
        self.assertFalse({r["key"] for r in train}&{r["key"] for r in dev})
        self.assertFalse({r["question"] for r in train}&{r["question"] for r in dev})
        for rows,n,lo,hi in ((train,16,2,7),(dev,2,8,13)):
            for t in TOPICS:self.assertEqual(sum(r["topic"]==t for r in rows),n)
            for r in rows:
                self.assertTrue(r["verified_final"])
                self.assertTrue(lo<=r["params"][0]<=hi)
                self.assertTrue(r["reasoning"].endswith("答案："+r["answer"]))
                self.assertGreaterEqual(len(r["reasoning"].splitlines()),3)
