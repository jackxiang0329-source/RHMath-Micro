import unittest
from rhmath_micro.academic_advanced import solve
class AdvancedTest(unittest.TestCase):
    def test_residue(self):
        self.assertEqual(solve("rational_residue",{"numerator":"x+1","denominator":"(x-2)^2","point":2})["answer"],"1")
        self.assertEqual(solve("rational_residue",{"numerator":"x-1","denominator":"x-1","point":1})["answer"],"0")
        self.assertEqual(solve("rational_residue",{"numerator":"1","denominator":"x*(x-1)^2","point":1})["answer"],"-1")
    def test_optimization(self):
        r=solve("constrained_quadratic",{"hessian":[[2,0],[0,2]],"linear":[0,0],"constant":0,"constraints":[[1,1]],"rhs":[1]})
        self.assertEqual(r["answer"],"(Matrix([[1/2], [1/2]]), 1/2, Matrix([[-1]]))")
    def test_ode(self):
        r=solve("second_order_ode",{"a":-3,"b":2,"initial":2,"derivative":3})
        self.assertEqual(r["answer"],"exp(2*x) + exp(x)")
        self.assertEqual(solve("second_order_ode",{"a":-2,"b":1,"initial":1,"derivative":2})["answer"],"(x + 1)*exp(x)")
    def test_markov(self):
        r=solve("markov_hitting_time",{"matrix":[["1/2","1/2",0],[0,"1/2","1/2"],[0,0,1]],"target":2})
        self.assertEqual(r["answer"],"Matrix([[4], [2], [0]])")
    def test_finite_field(self):
        r=solve("finite_field_gcd",{"p":5,"f":[-1,0,1],"g":[-1,1]})
        self.assertTrue(all(r["checks"].values()))
        self.assertTrue(r["answer"].startswith("(x - 1,"))
    def test_eigenbasis(self):
        r=solve("eigenbasis",{"matrix":[[2,1],[1,2]]})
        self.assertTrue(all(r["checks"].values()))
        self.assertIn("Matrix([[1, 0], [0, 3]])",r["answer"])
    def test_bayes(self):
        r=solve("bayes_discrete",{"priors":["1/3","2/3"],"likelihoods":["1/2","1/4"]})
        self.assertEqual(r["answer"],"Matrix([[1/2], [1/2]])")
    def test_heat(self):
        r=solve("heat_dirichlet",{"diffusivity":2,"coefficients":[1,2]})
        self.assertTrue(all(r["checks"].values()))
        self.assertIn("exp(-8*t)",r["answer"])
    def test_rejections(self):
        for op,p in [
            ("finite_field_gcd",{"p":4,"f":[1,1],"g":[1]}),
            ("eigenbasis",{"matrix":[[1,1],[0,1]]}),
            ("markov_hitting_time",{"matrix":[[1,0],[0,1]],"target":1}),
            ("second_order_ode",{"a":0,"b":1,"initial":0,"derivative":1}),
            ("bayes_discrete",{"priors":["1/2","1/2"],"likelihoods":[0,0]}),
            ("constrained_quadratic",{"hessian":[[2,0],[0,-2]],"linear":[0,0],"constant":0,"constraints":[[1,1]],"rhs":[1]})]:
            with self.assertRaises(ValueError):solve(op,p)
