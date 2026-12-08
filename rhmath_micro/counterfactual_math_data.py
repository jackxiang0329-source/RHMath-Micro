"""成对反事实数学课程：关键条件变化必须导致不同精确结论。"""
from fractions import Fraction as F
from math import gcd
from .reasoning_repair_data import Case,splits

FAMILIES=("modular-solvability","absolute-domain","correlated-variance","matrix-nullity","lp-threshold","finite-hom")
LEVELS=("school","school","university","university","graduate","graduate")

def pair(f,k):
    if f not in FAMILIES or type(k) is not int or not 2<=k<=20:raise ValueError("parameter")
    rows=[]
    for v in (0,1):
        if f=="modular-solvability":
            n=6*k;rhs=3*k+v;ans=3 if v==0 else 0
            q=f"How many residue classes x modulo {n} solve 3x congruent to {rhs} modulo {n}?"
            proof=(f"gcd(3,{n})=3 divides {rhs}. Division gives x congruent to {k} modulo {2*k}, exactly three classes modulo {n}." if v==0 else f"The difference 3x-{rhs} is not divisible by 3, whereas {n} is. There are no solutions.")
            assert sum((3*x-rhs)%n==0 for x in range(n))==ans
        elif f=="absolute-domain":
            bound=k+v;ans=v
            q=f"How many real solutions of |x-{k}|={k} lie in the open interval (0,{2*bound})?"
            proof=f"The candidates are 0 and {2*k}. Zero is excluded by the open interval. "+(f"The upper endpoint {2*k} is also excluded." if v==0 else f"The positive candidate {2*k} lies strictly below {2*bound}.")
            assert sum(0<x<2*bound for x in (0,2*k))==ans
        elif f=="correlated-variance":
            cov=k*v;ans=4*k-2*cov
            q=f"Random variables X,Y have variance {2*k} each and covariance {cov}. Find Var(X-Y)."
            proof=f"Variance of a difference is Var(X)+Var(Y)-2 Cov(X,Y), so the value is {2*k}+{2*k}-2*{cov}={ans}."
            C=((2*k,cov),(cov,2*k));assert 2*k>abs(cov)
            assert sum(a*b*C[i][j] for i,a in enumerate((1,-1)) for j,b in enumerate((1,-1)))==ans
        elif f=="matrix-nullity":
            ans=2-v
            q=f"Find the dimension of the kernel of the real matrix [[{k},1,0],[0,{v},0],[0,0,0]]."
            proof=(f"Only the first row imposes a constraint {k}x+y=0, giving rank 1 and nullity 2." if v==0 else f"The second row forces y=0, then the first forces x=0. Only z is free, so nullity is 1.")
            import sympy as s
            assert 3-s.Matrix([[k,1,0],[0,v,0],[0,0,0]]).rank()==ans
        elif f=="lp-threshold":
            power=2*k+v;ans=1-v
            q=f"On (0,1) with Lebesgue measure, f_n(x)=n^{k} on (0,n^(-{power})) and zero elsewhere. Find lim_(n->infinity) ||f_n||_2^2."
            proof=f"The squared L2 norm equals height squared times support length, n^({2*k}-{power})=n^({-v}). "+("It is identically 1." if v==0 else "It tends to zero.")
            for n in (2,3,7):assert F(n**(2*k),n**power)==F(1,n**v)
        else:
            n=4*k;m=2*k+v;ans=gcd(m,n)
            q=f"How many homomorphisms of additive groups are there from Z/{m}Z to Z/{n}Z?"
            proof=f"A homomorphism is determined by the image a of 1. The condition {m}a=0 modulo {n} has gcd({m},{n})={ans} solutions, each defining one homomorphism."
            assert sum(m*a%n==0 for a in range(n))==ans
        rows.append(Case(f"counterfactual-{f}-{k}-{v}",LEVELS[FAMILIES.index(f)],f,q,str(ans),proof))
    if rows[0].answer==rows[1].answer:raise ArithmeticError("counterfactual must change answer")
    return rows

def dataset():
    train=[pair(f,k) for k in (3,5,8,11) for f in FAMILIES]
    dev=[pair(f,17) for f in FAMILIES]
    retention=splits()["transfer"][:3]
    rows=[c for p in train+dev for c in p]+retention
    if len({c.key for c in rows})!=len(rows) or len({c.question for c in rows})!=len(rows):raise ValueError("split overlap")
    previous={c.question for rs in splits().values() for c in rs}
    if {c.question for p in train+dev for c in p}&previous:raise ValueError("historical overlap")
    return train,dev,retention
