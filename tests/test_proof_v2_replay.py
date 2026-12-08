import unittest
from rhmath_micro.proof_v2_replay import compare
class ReplayTest(unittest.TestCase):
    def test_compare(self):
        a={"rows":[dict(id=1,response="rfl",status="verified"),dict(id=2,response="simp",status="unverified")]}
        b={"rows":[dict(id=1,response="simp",status="unverified"),dict(id=2,response="rfl",status="verified")]}
        self.assertEqual(compare(a,b),dict(response_matches=0,status_matches=0,new_success=1,lost_success=1))
        with self.assertRaises(ValueError):compare(a,{"rows":b["rows"][::-1]})
