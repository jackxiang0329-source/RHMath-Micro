import unittest
from rhmath_micro.solve import solve_request
class GeneralMarkovTests(unittest.TestCase):
    def run_op(self,op,p):
        r=solve_request(dict(operation=op,parameters=p))
        self.assertEqual(r["status"],"verified",r)
        self.assertTrue(all(r["checks"].values()))
        return r
    def test_reducible(self):
        r=self.run_op("markov_stationary_family",dict(matrix=[[1,0,0],[0,1,0],["1/2","1/2",0]]))
        self.assertEqual(r["answer"],"Matrix([[1, 0], [0, 1], [0, 0]])")
        self.assertEqual(r["closed_classes"],[[0],[1]])
        self.assertEqual(r["transient_states"],[2])
        self.assertFalse(r["unique"])
    def test_periodic(self):
        r=self.run_op("markov_stationary_family",dict(matrix=[[0,1],[1,0]]))
        self.assertEqual(r["answer"],"Matrix([[1/2], [1/2]])")
        self.assertTrue(r["unique"])
    def test_two_closed_classes(self):
        r=self.run_op("markov_stationary_family",dict(matrix=[[0,1,0],[1,0,0],[0,0,1]]))
        self.assertEqual(r["answer"],"Matrix([[1/2, 0], [1/2, 0], [0, 1]])")
    def test_moments(self):
        r=self.run_op("markov_hitting_moments",dict(matrix=[["1/2","1/2"],[0,1]],target=1,initial=["1/2","1/2"]))
        self.assertEqual(r["answer"],"(Matrix([[2], [0]]), Matrix([[2], [0]]), 1, 2)")
        r=self.run_op("markov_hitting_moments",dict(matrix=[[0,1,0],[0,0,1],[0,0,1]],target=2,initial=[1,0,0]))
        self.assertEqual(r["answer"],"(Matrix([[2], [1], [0]]), Matrix([[0], [0], [0]]), 2, 0)")
    def test_reject(self):
        for op,p in [
            ("markov_stationary_family",dict(matrix=[[1,1],[0,1]])),
            ("markov_hitting_moments",dict(matrix=[[1,0],[0,1]],target=1,initial=[1,0])),
            ("markov_hitting_moments",dict(matrix=[[0,1],[1,0]],target=1,initial=[1,1]))]:
            self.assertEqual(solve_request(dict(operation=op,parameters=p))["status"],"unverified")
