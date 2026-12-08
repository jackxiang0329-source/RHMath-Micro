import unittest
import torch
from rhmath_micro.proof_search import DEFAULT_ORDER
from rhmath_micro.fast_proof_policy import mapping,rank_logits
class MockTokenizer:
    def encode(self,text,add_special_tokens=False):return [ord(text)]
class FastPolicyTests(unittest.TestCase):
    def test_label_remapping(self):
        tok=MockTokenizer();x=mapping(tok);y=mapping(tok,tuple(reversed(DEFAULT_ORDER)))
        self.assertEqual(x[DEFAULT_ORDER[0]],("A",65))
        self.assertEqual(y[DEFAULT_ORDER[0]],("J",74))
        logits=torch.zeros(128);logits[65]=8
        a=rank_logits(logits,x);b=rank_logits(logits,y)
        self.assertEqual(max(a,key=a.get),DEFAULT_ORDER[0])
        self.assertEqual(max(b,key=b.get),DEFAULT_ORDER[-1])
    def test_invalid(self):
        with self.assertRaises(ValueError):mapping(MockTokenizer(),DEFAULT_ORDER[:-1])
        with self.assertRaises(ValueError):rank_logits(torch.zeros(5),mapping(MockTokenizer()))
        x=torch.zeros(128);x[65]=float("nan")
        with self.assertRaises(ValueError):rank_logits(x,mapping(MockTokenizer()))
