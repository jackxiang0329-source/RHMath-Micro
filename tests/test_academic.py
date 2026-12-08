import unittest
from rhmath_micro.academic import solve,polynomial
class AcademicTests(unittest.TestCase):
    def test_calculus(self):
        self.assertEqual(solve("polynomial_integral",{"expr":"(x-x^2)^2","a":0,"b":1})["answer"],"1/30")
        self.assertEqual(solve("polynomial_derivative",{"expr":"x^4-3*x^2","order":2})["answer"],"12*x**2 - 6")
        self.assertEqual(solve("polynomial_roots",{"expr":"x^2+1"})["answer"],"()")
        self.assertEqual(solve("rational_series",{"a":3,"r":"-1/2"})["answer"],"2")
        self.assertEqual(solve("polynomial_division",{"numerator":"x^3-1","denominator":"x-1"})["answer"],"(x**2 + x + 1, 0)")
    def test_algebra(self):
        self.assertEqual(solve("characteristic_polynomial",{"matrix":[[2,1],[1,2]]})["answer"],"lambda**2 - 4*lambda + 3")
        self.assertEqual(solve("linear_system",{"matrix":[[2,1],[1,-1]],"rhs":[5,1]})["answer"],"Matrix([[2], [1]])")
        self.assertEqual(solve("matrix_power",{"matrix":[[1,1],[0,1]],"exponent":8})["answer"],"Matrix([[1, 8], [0, 1]])")
        self.assertEqual(solve("least_squares",{"matrix":[[1,0],[1,1],[1,2]],"rhs":[1,2,4]})["answer"],"Matrix([[5/6], [3/2]])")
    def test_graduate(self):
        self.assertEqual(solve("markov_stationary",{"matrix":[["3/4","1/4"],["1/2","1/2"]]})["answer"],"Matrix([[2/3], [1/3]])")
        self.assertEqual(solve("quadratic_minimum",{"matrix":[[2,0],[0,4]],"linear":[-2,-8],"constant":0})["answer"],"(Matrix([[1], [2]]), -9)")
        self.assertEqual(solve("linear_ode",{"a":2,"forcing":"2*x+1","initial":3})["answer"],"x + 3*exp(-2*x)")
    def test_refusal(self):
        for expr in ("__import__('os')","x**100","x/(x-1)","sin(x)","[x]","2.5*x"):
            with self.assertRaises((ValueError,SyntaxError)):polynomial(expr)
        for op,p in [
            ("linear_system",{"matrix":[[1,2],[2,4]],"rhs":[1,2]}),
            ("markov_stationary",{"matrix":[[1,0],[0,1]]}),
            ("quadratic_minimum",{"matrix":[[1,0],[0,-1]],"linear":[0,0],"constant":0}),
            ("rational_series",{"a":1,"r":1})]:
            with self.assertRaises(ValueError):solve(op,p)
