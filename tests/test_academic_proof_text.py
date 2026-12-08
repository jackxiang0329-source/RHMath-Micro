import unittest
from rhmath_micro.solve import solve_request
class ProofTextTest(unittest.TestCase):
    def test_proof_routes(self):
        for q in ("证明 (x-y)^2≥0","证明对任意实数 x^2+2*x*y+y^2>=0","证明恒等式 (x+y)^2=x^2+2*x*y+y^2"):
            r=solve_request(dict(question=q))
            self.assertEqual(r["status"],"verified",r)
            self.assertIn("conclusion_latex",r)
        for q in ("证明 x*y>=0","证明 x^2-1>=0","证明恒等式 x^2=x","当 x>=0 时证明 x>=0","证明 x^2>=0。再证明 y^2>=0"):
            self.assertEqual(solve_request(dict(question=q))["status"],"unverified",q)
    def test_composite_routes(self):
        cases=[
          ("求最小二乘系数、预测值及残差平方和, A=[[1],[1],[1]], b=[1,2,3], 预测矩阵 T=[[2]]","(Matrix([[2]]), Matrix([[4]]), 2)"),
          ('已知随机变量取值 [0,4], 先验概率 ["1/2","1/2"], 似然概率 ["1/4","3/4"], 求后验分布、期望和方差',"(Matrix([[1/4], [3/4]]), 3, 3)"),
          ('求转移矩阵 [["1/4","3/4"],[0,1]], 初始分布 ["1/2","1/2"] 到状态 1 的各状态及加权首次到达期望时间(状态从0编号)',"(Matrix([[4/3], [0]]), 2/3)"),
          ("求三角形 x>=0,y>=0,x/a+y/b<=1 上多项式的二重积分, a=1, b=2, 单项式[i,j,c]=[[2,0,1],[0,1,1]]","5/6")
        ]
        for q,a in cases:
            r=solve_request(dict(question=q));self.assertEqual(r.get("answer"),a,r)
