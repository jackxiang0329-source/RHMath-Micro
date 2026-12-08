import unittest
from collections import Counter
from fractions import Fraction
import math
from rhmath_micro.curriculum_v2 import TOPICS,balanced
from rhmath_micro.scoring import score

class V2(unittest.TestCase):
    def test_balance_and_math(self):
        a,b=balanced("train",10,42),balanced("dev",10,43)
        self.assertEqual(Counter(r[0] for r in a),{k:10 for k in TOPICS})
        self.assertEqual(Counter(r[0] for r in b),{k:10 for k in TOPICS})
        self.assertFalse({r[1] for r in a}&{r[1] for r in b})
        self.assertEqual(a,balanced("train",10,42))
        for kind,key,question,ans in a+b:
            if kind not in TOPICS[4:]:
                continue
            v=list(map(int,key.split(":")[1:]))
            if kind=="determinant":
                x,y,z,w=v
                self.assertEqual(int(ans)+y*z,x*w)
            elif kind=="modular":
                x,m=v
                self.assertEqual(x*int(ans)%m,1)
                self.assertTrue(0<int(ans)<m)
            elif kind=="combination":
                n,k=v
                self.assertEqual(int(ans)*math.factorial(k)*math.factorial(n-k),math.factorial(n))
            else:
                x,y,c,n=v
                self.assertEqual(int(ans),x**(n-1)*c+y*Fraction(x**(n-1)-1,x-1))
    def test_score(self):
        for text,answer in [("答案：2/4","1/2"),("1+2=3","3"),(r"$\frac{2}{4}$","1/2"),(r"\boxed{3}","3"),("x=1,y=-2","1,-2")]:
            self.assertTrue(score(text,answer)["math_correct"],text)
        self.assertFalse(score("1+2=3","3")["format_correct"])
        self.assertFalse(score("答案：3","3",True)["math_correct"])
        self.assertFalse(score("3 then 4","3")["math_correct"])
        self.assertFalse(score("答案：1/0","0")["math_correct"])
if __name__=="__main__":
    unittest.main()
