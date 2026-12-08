import unittest
from rhmath_micro.process_curriculum import generate,make,TOPICS
from rhmath_micro.process_adapt import score
class ProcessTest(unittest.TestCase):
    def test_partition_and_local(self):
        a=generate("train",16,42);b=generate("dev",4,20261208)
        self.assertEqual((len(a),len(b)),(96,24))
        self.assertFalse({r["key"] for r in a}&{r["key"] for r in b})
        for r in a+b:
            n=r["reference"]["error_step"]
            self.assertEqual(r["verified_local_errors"],[n] if n else [])
            self.assertTrue(score(r["target"],r["reference"],False,r["steps"])["all_correct"])
        for topic in TOPICS:
            self.assertTrue(any(r["topic"]==topic and r["reference"]["error_step"]==0 for r in b))
    def test_independent_fields(self):
        r=make("integral",3,2,4,1);ref=r["reference"]
        self.assertEqual(ref["correction"],"18")
        self.assertEqual(ref["answer"],"-9")
        self.assertTrue(score(r["target"],ref,False,3)["all_correct"])
        self.assertFalse(score(r["target"],ref,True,3)["all_correct"])
        bad='结果：{"error_step":1,"correction":"18","answer":"0"}'
        v=score(bad,ref,False,3);self.assertTrue(v["corrected"]);self.assertFalse(v["final_correct"])
        self.assertFalse(score('结果：{"error_step":1,"error_step":0,"correction":"none","answer":"-9"}',ref,False,3)["format_ok"])
