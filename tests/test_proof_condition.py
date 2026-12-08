import unittest
from fractions import Fraction
from rhmath_micro.proof_condition_data import dataset, examples, pair, FAMILIES
from rhmath_micro.logic_preference_data import dataset as original_dataset

class ProofConditionTest(unittest.TestCase):
    def test_split_and_preference(self):
        train, dev, held = dataset()
        self.assertEqual((len(train),len(dev),len(held)),(16,8,10))
        self.assertEqual(len({r["case"]["question"] for r in train+dev}|{c.question for c in held}),34)
        old_train,old_dev,old_held=original_dataset()
        self.assertFalse({r["case"]["question"] for r in train+dev}&({r["case"]["question"] for r in old_train+old_dev}|{c.question for c in old_held}))
        for r in train+dev:
            self.assertNotEqual(r["chosen"],r["rejected"])
            self.assertEqual(Fraction(r["case"]["answer"])==Fraction(r["rejected_answer"]),r["kind"]=="wrong_logic")
        self.assertEqual(sum(r["kind"]=="wrong_logic" for r in train),8)

    def test_exact_reference(self):
        for k in (2,3,61,70):
            a,_,_,_=examples("square-zero-rank",k)
            self.assertEqual(int(a.answer),(2*k+1)//2)
            b,_,_,_=examples("product-rank",k)
            self.assertEqual(int(b.answer),len(set(range(2*k))&set(range(k,3*k))))
            c,wrong,_,_=examples("uniform-derivative",k)
            self.assertEqual((c.answer,wrong),("0",str(k)))
            d,wrong,_,_=examples("projection-norm",k)
            self.assertEqual((d.answer,wrong),(str(k),"0"))
        for f in FAMILIES:
            with self.assertRaises(ValueError): pair(f,2,"unknown")
        with self.assertRaises(ValueError): examples("unknown",2)
