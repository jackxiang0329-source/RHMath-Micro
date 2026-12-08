import unittest
from rhmath_micro.reasoning_replay_data import curriculum,novel,schedule
from rhmath_micro.reasoning_repair_data import splits

class ReplayCurriculumTest(unittest.TestCase):
    def test_splits(self):
        g=curriculum()
        self.assertEqual([len(g[k]) for k in ("target","replay","target_dev","retention","new_family")],[6,6,4,9,3])
        a,b=schedule(g,"target_only"),schedule(g,"replay")
        self.assertEqual(len(a),12);self.assertEqual(len(b),12);self.assertEqual(a[:6],b[:6])
        self.assertEqual(len(set(c.key for c in a)),6);self.assertEqual(len(set(c.key for c in b)),12)
        self.assertFalse({c.question for c in b}&{c.question for rows in splits().values() for c in rows})
    def test_novel(self):
        for k in range(2,21):
            self.assertEqual(novel("school-remainder",k).answer,str(2*k+2))
            self.assertEqual(novel("university-projection",k).answer,str(2*k*k))
            self.assertEqual(novel("graduate-lp",k).answer,str(k*k))
        with self.assertRaises(ValueError):novel("graduate-lp",0)
