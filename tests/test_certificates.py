import json
import unittest
from rhmath_micro.certificates import balanced,verify,TOPICS,partition
from rhmath_micro.certificate_score import score
class CertificateTest(unittest.TestCase):
    def test_partitions_and_witnesses(self):
        a,b=balanced("train",50,42),balanced("dev",50,43)
        self.assertFalse({r["key"] for r in a}&{r["key"] for r in b})
        for r in a+b:
            self.assertEqual(partition(r["key"]),r["partition"])
            self.assertTrue(verify(r["topic"],r["problem"],r["certificate"]))
            self.assertTrue(score("推导\n证书："+json.dumps(r["certificate"]),r))
            self.assertFalse(score("证书："+json.dumps(r["certificate"]),r,True))
            self.assertFalse(score("证书：null",r))
    def test_noncanonical_bezout(self):
        self.assertTrue(verify("bezout",[30,18],[6,-1,2]))
        self.assertTrue(verify("bezout",[30,18],[6,2,-3]))
        self.assertFalse(verify("bezout",[30,18],[3,-1,2]))
        self.assertFalse(verify("bezout",[30,18],[6,1,2]))
    def test_bad_certificate(self):
        self.assertFalse(verify("crt",[[3,1],[5,2],[7,3]],[52,100]))
        self.assertFalse(verify("matrix_inverse",[1,2,3,4],[-2,[4,-2,-3,2]]))
        self.assertFalse(verify("polynomial",[[0]*6,[1,2,1]],[[0,0,0,1],[0,0]]))
        self.assertFalse(verify("bezout",[30,18],[True,1,2]))
