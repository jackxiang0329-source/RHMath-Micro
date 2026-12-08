import unittest
from fractions import Fraction
from rhmath_micro.curriculum import generate, correct, split
class CurriculumTests(unittest.TestCase):
    def test_splits(self):
        a,b=generate("train",200,42),generate("dev",100,43)
        self.assertFalse({r[1] for r in a}&{r[1] for r in b})
        self.assertEqual(len({r[1] for r in a}),200)
        self.assertEqual(a,generate("train",200,42))
        for part,rows in (("train",a),("dev",b)):
            for kind,key,q,answer in rows:
                self.assertEqual(split(key),part)
                nums=key.split(":")[1:]
                if kind=="fraction":
                    x,y=map(Fraction,nums)
                    self.assertEqual(Fraction(answer)-x,y)
                elif kind=="system":
                    import re
                    a,b,e,c,d,f=map(int,re.findall(r"-?\d+",q))
                    x,y=map(int,answer.split(","))
                    self.assertEqual(a*x+b*y,e)
                    self.assertEqual(c*x+d*y,f)
                elif kind=="derivative":
                    a,b,x=map(int,nums)
                    h=Fraction(1,100)
                    F=lambda t:a*t*t+b*t+1
                    self.assertEqual(Fraction(answer),(F(x+h)-F(x-h))/(2*h))
                else:
                    a,b,l,r=map(int,nums)
                    self.assertEqual(Fraction(answer),(r-l)*Fraction(a*l+b+a*r+b,2))
    def test_scoring(self):
        self.assertTrue(correct("答案：2/4","1/2"))
        self.assertTrue(correct("答案：1，-2","1,-2"))
        self.assertFalse(correct("中间计算 1/2","1/2"))
        self.assertFalse(correct("答案：1/0","0"))
        self.assertFalse(correct("答案：1/2 extra","1/2"))
if __name__=="__main__":
    unittest.main()
