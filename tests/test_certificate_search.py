import unittest
from rhmath_micro.certificate_search import select_verified

class SearchTests(unittest.TestCase):
    row=dict(topic="bezout",problem=[30,18],question="求最大公约数证书",certificate=[6,-1,2],trace="reference")
    def test_search_and_no_label_leak(self):
        def generate(problem,i,remaining):
            self.assertNotIn("certificate",problem)
            self.assertNotIn("trace",problem)
            return dict(text=["证书：[3,1,2]","证书：[6,2,-3]"][i],tokens=10)
        r=select_verified(self.row,generate,4,40)
        self.assertEqual(r["status"],"verified_certificate")
        self.assertEqual(r["used_tokens"],20)
        self.assertEqual(len(r["attempts"]),2)
    def test_abstention(self):
        def generate(problem,i,remaining):
            return dict(text="证书：[6,-1,2]",tokens=5,truncated=True)
        r=select_verified(self.row,generate,4,10)
        self.assertEqual(r["status"],"unverified")
        self.assertIsNone(r["answer"])
        self.assertEqual(len(r["attempts"]),2)
    def test_budget(self):
        with self.assertRaises(ValueError):
            select_verified(self.row,lambda p,i,r:dict(text="",tokens=r+1),2,10)
