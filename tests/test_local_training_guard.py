import unittest
from rhmath_micro.local_training_guard import stop_reason,estimate_hours
from rhmath_micro.resource_preflight import GIB

class LocalTrainingGuardTest(unittest.TestCase):
    def test_limits(self):
        self.assertIsNone(stop_reason(1799,1800,3*GIB,5*GIB))
        self.assertEqual(stop_reason(1800,1800,3*GIB,5*GIB),"time_budget")
        self.assertEqual(stop_reason(1,1800,3*GIB-1,5*GIB),"low_memory")
        self.assertEqual(stop_reason(1,1800,3*GIB,5*GIB-1),"low_disk")
        with self.assertRaises(ValueError):stop_reason(1,3601,3*GIB,5*GIB)

    def test_estimate(self):
        self.assertAlmostEqual(estimate_hours(1000000,100,2),1000000/50/3600)
        with self.assertRaises(ValueError):estimate_hours(1000,0,1)
