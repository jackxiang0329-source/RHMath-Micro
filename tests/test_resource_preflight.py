import unittest
from rhmath_micro.resource_preflight import GIB, assess, linux_memory

class ResourcePreflightTest(unittest.TestCase):
    def test_boundary(self):
        self.assertTrue(assess(16*GIB, 10*GIB)["allowed"])
        self.assertFalse(assess(16*GIB, 10*GIB-1)["allowed"])
        self.assertFalse(assess(16*GIB, 8*GIB, 7, 3)["allowed"])

    def test_invalid(self):
        for args in [(0,0,7,3),(16*GIB,17*GIB,7,3),(16*GIB,12*GIB,11,3),
                     (16*GIB,12*GIB,7,2),(16*GIB,12*GIB,float("nan"),3)]:
            with self.assertRaises(ValueError):
                assess(*args)

    def test_linux(self):
        self.assertEqual(linux_memory("MemTotal: 16384 kB\nMemFree: 20 kB\nMemAvailable: 10000 kB\n"),
                         (16384*1024,10000*1024))
        with self.assertRaises(KeyError):
            linux_memory("MemTotal: 16384 kB")
        with self.assertRaises(ValueError):
            linux_memory("MemTotal: 16384 MB\nMemAvailable: 10000 kB")
