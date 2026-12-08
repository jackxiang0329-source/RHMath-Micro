import unittest,json
import torch
from rhmath_micro.preference import hard_pairs,shape,assess,parse_answer
from rhmath_micro.dpo import dpo_loss

class PreferenceTest(unittest.TestCase):
    def test_hard_pairs(self):
        a,b=hard_pairs("train",10,42),hard_pairs("dev",10,43)
        self.assertEqual(len(a),60);self.assertEqual(len(b),60)
        self.assertFalse({r["key"] for r in a}&{r["key"] for r in b})
        for r in a+b:
            self.assertEqual(shape(parse_answer(r["chosen"])),shape(parse_answer(r["rejected"])))
            self.assertTrue(assess(r,r["chosen"]))
            self.assertFalse(assess(r,r["rejected"]))
            self.assertFalse(assess(r,r["chosen"],True))
            self.assertTrue(assess(r,json.dumps(r["certificate"])))
    def test_dpo_direction_and_split_gradient(self):
        c=torch.tensor(-5.,requires_grad=True);r=torch.tensor(-6.,requires_grad=True)
        loss=dpo_loss(c,r,-5.,-6.,0.1)
        self.assertAlmostEqual(float(loss.detach()),0.693147,places=5)
        loss.backward()
        slope=-0.1*torch.sigmoid(torch.tensor(0.))
        self.assertAlmostEqual(float(c.grad),float(slope),places=6)
        self.assertAlmostEqual(float(r.grad),float(-slope),places=6)
        self.assertLess(float(dpo_loss(torch.tensor(-4.),torch.tensor(-6.),-5.,-6.,0.1)),float(loss.detach()))
