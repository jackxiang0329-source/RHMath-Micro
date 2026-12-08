import unittest
from rhmath_micro.candidate_retest_data import cases
from rhmath_micro.proof_condition_data import dataset

class CandidateRetestDataTest(unittest.TestCase):
    def test_new_development_partition(self):
        rows=cases()
        self.assertEqual(len(rows),10)
        self.assertEqual(len({c.key for c in rows}),10)
        self.assertEqual(len({c.question for c in rows}),10)
        self.assertEqual([c.answer for c in rows[4:]],["8","15","3","1","0","0"])
        old=dataset()
        excluded={r["case"]["question"] for group in old[:2] for r in group}|{c.question for c in old[2]}
        self.assertFalse(excluded&{c.question for c in rows})
