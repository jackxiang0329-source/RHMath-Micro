"""数学逻辑偏好课程：显式错误条件、同答案错误证明与错误数值分开。"""
from dataclasses import asdict
from fractions import Fraction as F
from .reasoning_repair_data import make,splits
from .short_reasoning_data import FAMILIES

def pair(f,k,kind):
    if f not in FAMILIES or type(k) is not int or not 30<=k<=50 or kind not in ("wrong_answer","wrong_logic"):
        raise ValueError("pair parameters")
    c=make(f,k)
    if f=="radical":
        wrong=1
        bad=f"Squaring gives roots {k+1} and {-k}. Both satisfy the original equation, so sum both roots."
        logic=f"Squaring a real equation is reversible without a sign condition. Of the two roots, only {k+1} satisfies the original equation."
        assert (-k)**2==-k+k*(k+1) and -k<0
    elif f=="divisibility":
        wrong=4*k+1
        bad=f"Add counts {3*k+1} and {2*k}, and subtract the intersection {k} just once for exactly one divisor."
        logic=f"Each multiple of 12 is counted exactly once in the sum of the two counts. Subtract twice the intersection to obtain {c.answer}."
        assert sum((x%4==0)!=(x%6==0) for x in range(1,12*k+6))==int(c.answer)
        assert sum(x%4==0 or x%6==0 for x in range(1,12*k+6))==wrong
    elif f=="series":
        wrong=2*F(c.answer)
        bad=f"Each summand equals 1/(n+{k})-1/(n+{k+2}). Telescoping leaves the first two terms."
        logic=f"The two reciprocals differ by the original summand, not twice it. After telescoping and dividing by two, the value is {c.answer}."
        assert F(1,k+1)-F(1,k+3)==2*F(1,(k+1)*(k+3))
    elif f=="variance":
        wrong=0
        bad="Since X and Y are independent, both linear combinations are independent, so their covariance is zero."
        logic=f"Independence of X and Y also makes U and V independent. Bilinearity gives 2 Var(X)-3 Var(Y)={c.answer}."
        assert 2*k-3*(k+2)==int(c.answer)!=0
    elif f=="weak-limit":
        wrong=k*k+(k+2)**2
        bad="Weak convergence preserves norms, so the squared norm of the weak limit equals the squared norm of each vector."
        logic=f"Since each coordinate converges, x_n converges in norm to {k}e_1. Its weak limit therefore has squared norm {k*k}."
        assert (k+2)**2>0 and wrong!=int(c.answer)
    else:
        wrong=0
        bad="For each fixed n the tail expectation eventually vanishes. Interchange the supremum and limit to conclude zero."
        logic=f"For each fixed n the tail expectation stays equal to {k} as the threshold tends to infinity. Thus the supremum has limit {k}."
        M=k*k;n=M//k+1
        assert k*n>M and F(k*n,n)==k and M>=k
    assert F(wrong)!=F(c.answer)
    negative_answer=str(wrong) if kind=="wrong_answer" else c.answer
    return dict(key=c.key+":"+kind,case=asdict(c),kind=kind,
        chosen=" "+c.answer+"\n"+c.proof,
        rejected=" "+negative_answer+"\n"+(bad if kind=="wrong_answer" else logic),
        rejected_answer=negative_answer,
        audit="Exact reference and explicit erroneous mathematical assertion; authored contrast, not model-mined trace.")

def dataset():
    train=[pair(f,k,kind) for k,kind in ((31,"wrong_answer"),(32,"wrong_logic"),(33,"wrong_answer"),(34,"wrong_logic")) for f in FAMILIES]
    dev=[pair(f,k,kind) for k,kind in ((37,"wrong_answer"),(38,"wrong_logic")) for f in FAMILIES]
    held=[make(f,40) for f in FAMILIES]+splits()["transfer"]
    q=[r["case"]["question"] for r in train+dev]+[c.question for c in held]
    keys=[r["key"] for r in train+dev]
    if len(q)!=len(set(q)) or len(keys)!=len(set(keys)):raise ValueError("overlap")
    previous={c.question for rows in splits().values() for c in rows}
    if {r["case"]["question"] for r in train+dev}&previous:raise ValueError("historical overlap")
    return train,dev,held
