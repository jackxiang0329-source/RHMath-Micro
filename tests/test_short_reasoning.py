import unittest
from rhmath_micro.short_reasoning_data import dataset,FAMILIES
from rhmath_micro.cloud_train import paired_by_domain
class ShortReasoningTest(unittest.TestCase):
    def test_curriculum(self):
        train,dev,transfer=dataset()
        self.assertEqual((len(train),len(dev),len(transfer)),(12,6,3))
        self.assertEqual({x["case"].family for x in train},set(FAMILIES))
        self.assertFalse({x["case"].family for x in train}&{x.family for x in transfer})
        self.assertTrue(all(x["compact"] for x in train))
    def test_expanded_domains(self):
        def r(k,d):return dict(key=k,domain=d,correct=True,complete=True,seconds=1)
        a=[r("1","academic:calculus"),r("2","academic:linear")]
        self.assertEqual(set(paired_by_domain(a,a)),{"academic:calculus","academic:linear"})
        with self.assertRaises(ValueError):paired_by_domain(a,a[:1])
