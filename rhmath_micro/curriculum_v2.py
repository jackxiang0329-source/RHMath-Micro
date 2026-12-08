"""按八个题型平衡采样的原创课程；原始开发集不作盲测。"""
from fractions import Fraction
import math
import random
from .curriculum import make,split
TOPICS=("fraction","system","derivative","integral","determinant","modular","combination","recurrence")

def extended(rng):
    kind=rng.choice(TOPICS[4:])
    if kind=="determinant":
        a,b,c,d=[rng.randint(-12,12) for _ in range(4)]
        # 规范化转置，避免等价转置跨分区。
        key=min((a,b,c,d),(a,c,b,d))
        return kind,"determinant:"+":".join(map(str,key)),f"求二阶行列式 |{a} {b}; {c} {d}| 的值。",str(a*d-b*c)
    if kind=="modular":
        m=rng.randint(7,199)
        a=rng.randrange(1,m)
        if math.gcd(a,m)!=1:
            return None
        return kind,f"modular:{a}:{m}",f"求 {a} 模 {m} 的最小正整数乘法逆元。",str(pow(a,-1,m))
    if kind=="combination":
        n=rng.randint(8,70)
        k=rng.randint(2,n-2)
        k=min(k,n-k)
        return kind,f"combination:{n}:{k}",f"计算组合数 C({n},{k})。",str(math.comb(n,k))
    a,b,c,n=rng.randint(-5,5),rng.randint(-5,5),rng.randint(-9,9),rng.randint(3,12)
    if abs(a)<2:
        return None
    val=c
    for _ in range(n-1):
        val=a*val+b
    return kind,f"recurrence:{a}:{b}:{c}:{n}",f"数列满足 a_1={c}，a_(k+1)=({a})a_k+({b})，求 a_{n}。",str(val)

def balanced(part,per_topic,seed):
    if part not in ("train","dev") or not 1<=per_topic<=100:
        raise ValueError("unsupported curriculum budget")
    rng=random.Random(seed)
    groups={k:{} for k in TOPICS}
    for _ in range(200000):
        row=(make if rng.randrange(2)==0 else extended)(rng)
        if row and split(row[1])==part:
            group=groups[row[0]]
            if len(group)<per_topic:
                group.setdefault(row[1],row)
        if all(len(v)==per_topic for v in groups.values()):
            rows=[r for g in groups.values() for r in g.values()]
            rng.shuffle(rows)
            return rows
    raise RuntimeError("insufficient unique curriculum examples")
