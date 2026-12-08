"""面向真实错误的定向重训与知识回放对照，保持题目、底座和更新预算一致。"""
from dataclasses import asdict
from fractions import Fraction
from .reasoning_repair_data import Case, make, splits

def novel(family,k):
    if type(k) is not int or not 2<=k<=20:raise ValueError("parameter")
    if family=="school-remainder":
        # 同余与不等式联合，枚举独立核对计数。
        n=12*k+7
        count=sum(x%4==1 and x%3!=0 for x in range(1,n+1))
        q=f"Count integers x in [1,{n}] with x congruent to 1 modulo 4 and not divisible by 3."
        a=2*k+2
        proof=f"In each full block of 12, residues 1 and 5 qualify, while 9 is divisible by 3. There are {k} full blocks and the remaining seven integers contain two qualifying residues. The count is {a}."
        level="school"
        if count!=a:raise ArithmeticError("independent remainder check")
    elif family=="university-projection":
        # 斜投影并非正交投影，直接矩阵平方和范数交叉核验。
        a=2*k*k
        q=f"Let P be the matrix [[1,0],[{k},0]] in the standard Euclidean inner product. Find the squared Frobenius norm of P-P^T and explain whether P is an orthogonal projection."
        proof=f"Direct multiplication gives P^2=P, so P is a projection. P-P^T has off-diagonal entries {-k} and {k} and zero diagonal. The squared Frobenius norm is {a}; since P is not symmetric it is not an orthogonal projection."
        level="university"
        mat=[[1,0],[k,0]]
        if sum((mat[i][j]-mat[j][i])**2 for i in range(2) for j in range(2))!=a:raise ArithmeticError("matrix check")
    elif family=="graduate-lp":
        # 精确积分与极限条件：点态收敛不蕴含L2收敛。
        a=k*k
        q=f"On (0,1) with Lebesgue measure define f_n(x)={k}n on (0,1/n^2) and zero elsewhere. Find lim_(n->infinity) ||f_n||_2^2 and justify whether f_n tends to zero in L2."
        proof=f"For each x>0 the support eventually excludes x, so pointwise convergence is to zero. The integral of |f_n|^2 is ({k}n)^2/n^2={a} for every n. Thus the limit is {a} and convergence to zero in L2 fails."
        level="graduate"
        if any(Fraction((k*n)**2,n*n)!=a for n in (1,2,7,19)):raise ArithmeticError("integral check")
    else:raise ValueError("unknown family")
    return Case(f"{family}-{k}",level,family,q,str(a),proof)

def curriculum():
    old=splits()
    # 只借用历史已发现的错误家族，不把原来的选模/迁移题当训练题。
    target=[make(f,k) for k in (11,12,13) for f in ("variance","tail-expectation")]
    replay=[make(f,k) for k in (14,15) for f in ("radical","series","weak-limit")]
    groups={
      "target":target,"replay":replay,
      "target_dev":[make(f,k) for k in (17,19) for f in ("variance","tail-expectation")],
      "retention":old["select"][:6]+old["transfer"][:3],
      "new_family":[novel(f,8) for f in ("school-remainder","university-projection","graduate-lp")]
    }
    train=target+replay;dev=groups["target_dev"]+groups["retention"]+groups["new_family"]
    if len({c.key for c in train+dev})!=len(train+dev) or len({c.question for c in train+dev})!=len(train+dev):
        raise ValueError("duplicate/overlap")
    previous={c.question for rows in old.values() for c in rows}
    if {c.question for c in train}&previous:raise ValueError("historical question overlap")
    if {c.family for c in groups["new_family"]}&{c.family for c in train+groups["retention"]}:raise ValueError("family overlap")
    # 独立算式核对目标家族；尾部期望用显式整数见证，而非有限采样推断无穷极限。
    for c in target+groups["target_dev"]:
        k=int(c.key.rsplit("-",1)[1])
        if c.family=="variance":
            ref=sum(x*y*v for x,y,v in [(2,1,k),(1,-3,k+2)])
            if Fraction(c.answer)!=ref:raise ArithmeticError("covariance")
        else:
            for M in (0,10,1000):
                n=M//k+1
                if not k*n>M or Fraction(k*n,n)!=Fraction(c.answer):raise ArithmeticError("tail witness")
    return groups

def schedule(groups,arm):
    if arm=="target_only":return groups["target"]+groups["target"]
    if arm=="replay":return groups["target"]+groups["replay"]
    raise ValueError("unknown arm")
