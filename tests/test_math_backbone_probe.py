import unittest
from rhmath_micro.math_backbone_probe import terminal,eval_score,sample
class MathBackboneTests(unittest.TestCase):
    def test_terminal(self):
        for text in ("推导\n答案：2/4",r"\boxed{\frac{2}{4}}",r"答案：-\frac{-2}{4}",r"答案：$\frac{1}{2}$",r"\[\boxed{1/2}\]"):
            self.assertEqual(terminal(text),"1/2",text)
        for text in ("x=1/2","答案：1/2\n其他","答案：1/0",r"\boxed{\frac{1}{0}}","答案：1/2, 3"):
            self.assertIsNone(terminal(text),text)
        self.assertFalse(eval_score("答案：1/2","1/2",True)["relaxed"])
    def test_sample(self):
        r=sample();self.assertEqual(len(r),8);self.assertEqual(len({x["topic"] for x in r}),8)
