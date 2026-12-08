import unittest
from fractions import Fraction
from rhmath_micro.logic_preference_data import dataset,pair
from rhmath_micro.logic_preference import stats
class LogicPreferenceTest(unittest.TestCase):
    def test_data(self):
        train,dev,held=dataset()
        self.assertEqual((len(train),len(dev),len(held)),(24,12,12))
        self.assertEqual(len({r["case"]["question"] for r in train+dev}|{c.question for c in held}),48)
        for r in train+dev:
            self.assertNotEqual(r["chosen"],r["rejected"])
            self.assertEqual(Fraction(r["rejected_answer"])==Fraction(r["case"]["answer"]),r["kind"]=="wrong_logic")
        self.assertEqual(sum(r["kind"]=="wrong_logic" for r in train),12)
        self.assertEqual(sum(c.level=="graduate" for c in held),4)
        with self.assertRaises(ValueError):pair("variance",3,"wrong_logic")
    def test_preference_is_not_generation(self):
        rows=[pair("variance",37,"wrong_logic")]
        result=stats(rows,[(-3.,-2.)],[(-2.,-4.)])
        self.assertEqual(result["preferred"],1)
        self.assertEqual(result["mean_relative"],3.)
        self.assertEqual(result["mean_chosen_delta"],1.)
