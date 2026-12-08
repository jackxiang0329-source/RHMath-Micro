import unittest
from rhmath_micro.reasoning_adapt import score
class ReasoningScoreTests(unittest.TestCase):
    def test_final(self):
        self.assertTrue(score("推导\n答案：2/4","1/2",False)["correct"])
        for r in ("1/2","答案：1/2\n其他","答案：1/0"):
            self.assertFalse(score(r,"1/2",False)["correct"])
        self.assertFalse(score("答案：1/2","1/2",True)["correct"])
