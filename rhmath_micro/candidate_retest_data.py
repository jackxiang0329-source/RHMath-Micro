"""独立新增开发题，检验证明条件权重的同家族及跨学科迁移。"""
from fractions import Fraction
from math import comb,gcd
from .reasoning_repair_data import Case
from .proof_condition_data import dataset,examples,FAMILIES

def cases():
    same=[examples(f,73)[0] for f in FAMILIES]
    # 参考答案经独立代数或枚举核对，开发题不加入训练。
    assert sum((x*x-1)%24==0 for x in range(24))==8
    assert comb(6,2)==15
    import sympy as s
    A=s.Matrix([[2,1,0],[0,2,1],[0,0,2]]);N=A-2*s.eye(3)
    assert N**3==s.zeros(3) and N**2!=s.zeros(3)
    assert sum(Fraction(1,2**(j+1))*j for j in range(1,30))==1-Fraction(31,2**30)
    new=[
        Case("retest-crt-24","school","crt","How many residue classes modulo 24 satisfy x^2=1 modulo 24?","8","Modulo 8 there are four odd classes; modulo 3 there are two nonzero classes. CRT gives eight classes."),
        Case("retest-combination-6","school","combination","From six distinct objects choose two. How many unordered choices are there?","15","There are 6*5 ordered choices and each unordered pair is counted twice."),
        Case("retest-jordan-3","university","minimal-polynomial","What is the degree of the minimal polynomial of [[2,1,0],[0,2,1],[0,0,2]]? Justify.","3","For N=A-2I, N^3=0 but N^2 is nonzero. The minimal polynomial is (t-2)^3."),
        Case("retest-geometric-mean","university","geometric-expectation","A nonnegative integer random variable has P(X=j)=2^(-j-1) for j>=0. Find E[X].","1","Differentiate the convergent geometric series sum r^j=1/(1-r) at r=1/2 and multiply by r/2."),
        Case("retest-compact-l2","graduate","compact-diagonal","On l^2, T e_n=e_n/n for n>=1. Find the distance in operator norm from T to the compact operators.","0","Truncating the diagonal after N entries gives a finite-rank operator and norm error 1/(N+1). Thus T is compact and its distance is zero."),
        Case("retest-measure-tail","graduate","measure-nesting","Let E_n=(0,1/n) in (0,1) with Lebesgue measure. Find the measure of the intersection over all n>=1, justifying the limit.","0","The sets decrease to the empty set; continuity from above applies since the first set has finite measure.")
    ]
    old=dataset()
    forbidden={r["case"]["question"] for group in old[:2] for r in group}|{c.question for c in old[2]}
    rows=same+new
    if len({c.key for c in rows})!=10 or len({c.question for c in rows})!=10 or forbidden&{c.question for c in rows}:raise ValueError("evaluation overlap")
    return rows
