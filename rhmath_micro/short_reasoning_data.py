"""同题同更新次数的精简证明蒸馏消融，保留必要数学论证。"""
from .reasoning_repair_data import make,splits
from fractions import Fraction

FAMILIES=("radical","divisibility","series","variance","weak-limit","tail-expectation")
def concise(c,k):
    if c.family=="radical":
        return f"Require x>=0. Squaring gives (x-{k+1})(x+{k})=0; the positive root {k+1} satisfies the original equation and the negative root is excluded."
    if c.family=="divisibility":
        return f"Multiples of 4, 6 and 12 number {3*k+1}, {2*k}, {k}; exactly one means subtract both counts of the overlap: {3*k+1}+{2*k}-2*{k}={3*k+1}."
    if c.family=="series":
        return f"Write each term as (1/(n+{k})-1/(n+{k+2}))/2. The partial sum telescopes to half the first two terms minus two terms tending to zero, giving {c.answer}."
    if c.family=="variance":
        return f"Covariance is bilinear: 2 Var(X)-3 Var(Y)-5 Cov(X,Y). Independence gives Cov(X,Y)=0, so the result is {c.answer}."
    if c.family=="weak-limit":
        return f"For every y in l^2, y_n tends to 0; <x_n,y>={k}y_1+{k+2}y_n tends to {k}y_1. The weak limit is {k}e_1, squared norm {k*k}."
    if c.family=="tail-expectation":
        return f"E|X_n|={k} bounds every tail expectation. For each finite M choose integer n>M/{k}; the indicator retains all nonzero mass, so the supremum equals {k} and its limit is {k}."
    raise ValueError("family")
def dataset():
    train=[dict(case=make(f,k),compact=concise(make(f,k),k)) for k in (21,22) for f in FAMILIES]
    # 新参数开发与不同家族迁移；不是全项目秘密盲测。
    dev=[make(f,24) for f in FAMILIES]
    transfer=splits()["transfer"][:3]
    rows=[x["case"] for x in train]+dev+transfer
    if len({x.key for x in rows})!=len(rows) or len({x.question for x in rows})!=len(rows):raise ValueError("split overlap")
    if {x["case"].family for x in train}&{x.family for x in transfer}:raise ValueError("family overlap")
    return train,dev,transfer
