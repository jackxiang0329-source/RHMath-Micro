import unittest
from rhmath_micro.planner_transfer import validate,TRANSFER,TRANSFER_NEG
class TransferTest(unittest.TestCase):
    def test_new_reference(self):
        validate()
        self.assertEqual(len(TRANSFER),12)
        self.assertEqual(len(TRANSFER_NEG),6)
