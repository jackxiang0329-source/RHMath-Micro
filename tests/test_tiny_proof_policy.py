import unittest
from rhmath_micro.tiny_proof_policy import training_goals,features,metrics
from rhmath_micro.proof_search import TASKS
class TinyPolicyTests(unittest.TestCase):
    def test_no_exact_goal_overlap(self):
        a=training_goals()
        self.assertEqual(len(a),24)
        self.assertFalse({r["goal"] for r in a}&{v[1] for v in TASKS.values()})
    def test_features(self):
        x=features("(a : Int) : 2*a=2*a")
        self.assertEqual(len(x),512)
        self.assertEqual(x,features("(a : Int) : 7*a=7*a"))
        self.assertAlmostEqual(sum(v*v for v in x),1.)
    def test_budget(self):
        r=[dict(labels=[0,1,0]),dict(labels=[0,0,0])]
        self.assertEqual(metrics(r,[[0,1,2],[0,1,2]],2),dict(total=2,verified=1,attempts=4,budget=2))
