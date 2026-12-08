import unittest
from rhmath_micro.local_tex_sft import extract
class TexSftTest(unittest.TestCase):
    def test_pairs(self):
        q=r"求函数 $x^2$ 在区间 $[0,1]$ 的积分值。"
        a=r"由幂函数积分公式，得到 $\int_0^1 x^2 dx=\frac13$，所以答案是三分之一。"
        raw=r"\begin{exercise}"+q+r"\end{exercise}"+"\n"+r"\begin{solution}"+a+r"\end{solution}"
        r=extract(raw);self.assertEqual(len(r),1);self.assertEqual(r[0]["question"],q);self.assertEqual(r[0]["solution"],a)
        self.assertEqual(extract("% "+raw.split("\n")[0]),[])
        self.assertEqual(extract(raw.replace(q,q+r"\input{other}")),[])
        self.assertEqual(extract(raw.replace("\n","\n额外文字\n")),[])
        with self.assertRaises(ValueError):extract(raw+r"\begin{exercise}")
    def test_nested(self):
        with self.assertRaises(ValueError):extract(r"\begin{exercise}\begin{solution}\end{solution}\end{exercise}")
