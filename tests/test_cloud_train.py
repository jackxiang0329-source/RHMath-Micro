import unittest
from rhmath_micro.cloud_train import plan,paired

class CloudTrainTest(unittest.TestCase):
    def test_plan(self):
        self.assertEqual(plan("auto","lora",32,1024,30)["steps"],32)
        for args in [("cpu","qlora",32,1024,30),("cuda","lora",257,1024,30),("cuda","lora",32,4096,30),("cuda","lora",32,1024,61)]:
            with self.assertRaises(ValueError):plan(*args)
    def test_paired(self):
        def row(k,correct,complete=True):
            return dict(key=k,correct=correct,complete=complete,seconds=1)
        a=[row("x",True),row("y",False)];b=[row("x",False),row("y",True)]
        self.assertEqual((paired(a,b)["gained"],paired(a,b)["lost"]),(1,1))
        with self.assertRaises(ValueError):paired(a,b[:1])
        with self.assertRaises(ValueError):paired(a,a+[a[0]])
