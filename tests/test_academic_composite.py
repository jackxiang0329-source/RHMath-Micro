import unittest
from rhmath_micro.solve import solve_request
class CompositeTests(unittest.TestCase):
    def run_op(self,op,p,expected):
        r=solve_request({"operation":op,"parameters":p})
        self.assertEqual(r.get("answer"),expected,r)
        self.assertTrue(all(r["checks"].values()))
    def test_regression(self):
        self.run_op("least_squares_prediction",dict(matrix=[[1,0],[1,1],[1,2]],rhs=[1,2,4],predict=[[1,3]]),"(Matrix([[5/6], [3/2]]), Matrix([[16/3]]), 1/6)")
    def test_bayes(self):
        self.run_op("bayes_posterior_moments",dict(values=[0,2],priors=["1/3","2/3"],likelihoods=["1/2","1/4"]),"(Matrix([[1/2], [1/2]]), 1, 1)")
    def test_markov(self):
        self.run_op("markov_initial_hitting",dict(matrix=[["1/2","1/2",0],[0,"1/2","1/2"],[0,0,1]],target=2,initial=["1/2","1/4","1/4"]),"(Matrix([[4], [2], [0]]), 5/2)")
    def test_triangle(self):
        self.run_op("triangle_integral",dict(terms=[[1,1,1],[0,0,1]],a=2,b=3),"9/2")
        self.run_op("triangle_integral",dict(terms=[[0,0,1]],a=1,b=1),"1/2")
    def test_invalid(self):
        for op,p in [
          ("least_squares_prediction",dict(matrix=[[1,1],[2,2]],rhs=[1,2],predict=[[1,3]])),
          ("bayes_posterior_moments",dict(values=[0,2],priors=["1/2","1/2"],likelihoods=[0,0])),
          ("markov_initial_hitting",dict(matrix=[[1,0],[0,1]],target=1,initial=[1,0])),
          ("triangle_integral",dict(terms=[[1,1,1],[1,1,2]],a=2,b=3))]:
            self.assertEqual(solve_request({"operation":op,"parameters":p})["status"],"unverified")
