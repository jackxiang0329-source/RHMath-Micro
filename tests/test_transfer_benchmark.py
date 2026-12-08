import itertools,math,unittest
from fractions import Fraction
from rhmath_micro.transfer_benchmark import dataset,check
class TransferBenchmarkTests(unittest.TestCase):
    def test_independent_answers(self):
        actual={}
        actual["N01"]=sum(2026%n==0 and 2025%(n+1)==0 for n in range(1,2027))
        actual["N02"]=next(k for k in range(1,101) if pow(7,k,100)==1)
        actual["N03"]=sum(math.gcd(n,30)==1 for n in range(1,1001))
        actual["N04"]=sum(next(k for k in range(10) if n%5**(k+1)!=0) for n in range(1,101))
        actual["C01"]=sum(b-a>1 and c-b>1 for a,b,c in itertools.combinations(range(1,11),3))
        actual["C02"]=sum(all(sum(seq[:i])*2<=i for i in range(1,9)) for seq in itertools.product((0,1),repeat=8) if sum(seq)==4)
        actual["C03"]=sum(all(abs(p.index(a)-p.index(b))>1 for a,b in ((0,1),(2,3),(4,5))) for p in itertools.permutations(range(8)))
        actual["C04"]=sum(sum(t)==7 for t in itertools.product(range(1,5),repeat=3))
        a,b=2,5
        for _ in range(2,6):a,b=b,5*b-3*a
        actual["A01"]=b
        actual["A02"]=25 # AM-GM: x+y>=8, equality x=y=4.
        # x^3 ≡ 1, hence x^10+x^5+1 ≡ x+x²+1 ≡ 0.
        actual["A03"]=0
        actual["A04"]=Fraction(14**2,2) # (a²+b²+c²)²=2(a⁴+b⁴+c⁴) for a+b+c=0.
        actual["L01"]=5*(25-4)-2*(10-4)+2*(4-10)
        actual["L02"]=3 # 幂等矩阵特征值为 0 或 1，且可对角化。
        actual["L03"]=2 # 第二行是第一行的两倍，另两行线性无关。
        actual["L04"]=3**3*(-2)
        actual["P01"]=Fraction(sum(a*b%2==0 for a,b in itertools.combinations(range(1,6),2)),10)
        actual["P02"]=Fraction(sum(s[0]==1 and sum(s)==3 for s in itertools.product((0,1),repeat=5)),32)
        outcomes=[(a,b) for a,b in itertools.product(range(1,7),repeat=2) if (a+b)%2==0]
        actual["P03"]=Fraction(sum(a==b for a,b in outcomes),len(outcomes))
        actual["P04"]=Fraction(sum(all(i!=v for i,v in enumerate(p)) for p in itertools.permutations(range(4))),24)
        actual["S01"]=max(x**3-3*x for x in (-2,-1,1,2))
        actual["S02"]=Fraction(1,3)-Fraction(1,2)+Fraction(1,5)
        actual["S03"]=sum(n*n for n in range(1,11))
        actual["S04"]=Fraction(1,2)*(1+Fraction(1,2)) # telescoping
        for row in dataset():self.assertEqual(Fraction(row["expected"]),actual[row["id"]],row["id"])
    def test_scoring(self):
        self.assertTrue(check("推导\n答案：1/2","2/4"))
        self.assertTrue(check(r"答案：\frac{3}{4}","3/4"))
        self.assertFalse(check("1/2","1/2",True))
        self.assertFalse(check("答案：1/2 或 2/3","1/2"))
        self.assertFalse(check("答案：1/0","1"))
