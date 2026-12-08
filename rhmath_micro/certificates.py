"""结构化数学证书：题面数据与证书分离，独立精确校验。"""
import math
import random
import hashlib
from fractions import Fraction

TOPICS=("bezout","crt","polynomial","matrix_inverse")

def add(a,b):
    out=[0]*max(len(a),len(b))
    for i,v in enumerate(a): out[i]+=v
    for i,v in enumerate(b): out[i]+=v
    while len(out)>1 and out[-1]==0: out.pop()
    return out

def mul(a,b):
    out=[0]*(len(a)+len(b)-1)
    for i,x in enumerate(a):
        for j,y in enumerate(b): out[i+j]+=x*y
    return add(out,[0])

def egcd(a,b):
    r,s,t=a,1,0
    u,v,w=b,0,1
    while u:
        q=r//u
        r,u=u,r-q*u
        s,v=v,s-q*v
        t,w=w,t-q*w
    return r,s,t

def canonical_key(topic,p):
    import json
    if topic=="bezout": p=sorted(p)
    if topic=="crt": p=sorted(p)
    return topic+":"+json.dumps(p,separators=(",",":"))

def partition(key):
    return "dev" if int(hashlib.sha256(key.encode()).hexdigest(),16)%5==0 else "train"

def create(topic,rng):
    if topic=="bezout":
        a,b=sorted(rng.sample(range(100,10000),2))
        p=[a,b]
        d,s,t=egcd(a,b)
        cert=[d,s,t]
        q=f"求 gcd({a},{b})，并给出整数 s,t 使 {a}s+{b}t=gcd。"
        trace=f"使用扩展欧几里得算法，得到 d={d}，s={s}，t={t}。核验：{a}×({s})+{b}×({t})={d}，且 d 同时整除两数。"
    elif topic=="crt":
        mods=rng.sample([11,13,17,19,23,29,31,37,41,43,47],3)
        p=sorted([[m,rng.randrange(m)] for m in mods])
        M=math.prod(m for m,a in p)
        parts=[(M//m)*pow(M//m,-1,m)*a for m,a in p]
        x=sum(parts)%M
        cert=[x,M]
        q="求满足 "+ "、".join(f"x≡{a} (mod {m})" for m,a in p)+" 的最小非负整数 x 及解的周期 M。"
        trace=f"三个模数两两互素，M={M}。CRT 构造项为 {parts}，其和对 M 取模得 x={x}。代回余数为 {[x%m for m,a in p]}。"
    elif topic=="polynomial":
        d=[rng.randint(-5,5),rng.randint(-5,5),1]
        quot=[rng.randint(-9,9) for _ in range(4)]
        if quot[-1]==0: quot[-1]=1
        rem=[rng.randint(-9,9),rng.randint(-9,9)]
        p=[add(mul(d,quot),rem),d]
        cert=[quot,rem]
        q=f"按常数项到最高次项的顺序，给定多项式系数 P={p[0]}、D={d}。求 P 除以 D 的商 Q 和余数 R 的系数列表（R 保留两项）。"
        trace=f"长除法得到 Q={quot}，R={rem}。乘积 DQ={mul(d,quot)}，加余数恢复 P={p[0]}，且余数次数小于 2。"
    elif topic=="matrix_inverse":
        while True:
            a,b,c,d=[rng.randint(-12,12) for _ in range(4)]
            det=a*d-b*c
            if det: break
        p=[a,b,c,d]
        cert=[det,[d,-b,-c,a]]
        q=f"给定矩阵 A=[[{a},{b}],[{c},{d}]]，求非零行列式 D 及整数矩阵 B（按行展开），使 AB=BA=D I，并说明逆矩阵。"
        trace=f"行列式 D={det}，伴随矩阵按行展开为 {cert[1]}，左右乘积均为 D I，因此 A 的逆矩阵为 B/D。"
    else: raise ValueError("unknown topic")
    return dict(topic=topic,problem=p,key=canonical_key(topic,p),question=q,certificate=cert,trace=trace)

def verify(topic,p,cert):
    """独立验证证书，不使用生成器保存的标准答案；接受等价 Bezout 系数。"""
    def ints(xs,n):
        return isinstance(xs,list) and len(xs)==n and all(type(x) is int and abs(x)<=10**12 for x in xs)
    if topic=="bezout":
        if not ints(p,2) or not ints(cert,3): return False
        a,b=p; d,s,t=cert
        return d>0 and a%d==0 and b%d==0 and a*s+b*t==d
    if topic=="crt":
        if not isinstance(p,list) or len(p)!=3 or not all(ints(z,2) for z in p) or not ints(cert,2): return False
        x,M=cert
        mods=[z[0] for z in p]
        return all(m>1 and 0<=r<m for m,r in p) and all(math.gcd(mods[i],mods[j])==1 for i in range(3) for j in range(i)) and M==math.prod(mods) and 0<=x<M and all(x%m==r for m,r in p)
    if topic=="polynomial":
        if not isinstance(p,list) or len(p)!=2 or not ints(p[0],6) or not ints(p[1],3) or p[1][-1]!=1: return False
        if not isinstance(cert,list) or len(cert)!=2 or not ints(cert[0],4) or not ints(cert[1],2): return False
        # 直接逐系数核验，而不是调用构造器的乘法。
        P,D=p; Q,R=cert
        return all(P[i]==sum(D[j]*Q[i-j] for j in range(3) if 0<=i-j<4)+(R[i] if i<2 else 0) for i in range(6))
    if topic=="matrix_inverse":
        if not ints(p,4) or not isinstance(cert,list) or len(cert)!=2 or type(cert[0]) is not int or not ints(cert[1],4): return False
        a,b,c,d=p; D=cert[0]; e,f,g,h=cert[1]
        return D!=0 and D==a*d-b*c and [a*e+b*g,a*f+b*h,c*e+d*g,c*f+d*h]==[D,0,0,D] and [e*a+f*c,e*b+f*d,g*a+h*c,g*b+h*d]==[D,0,0,D]
    return False

def balanced(part,per_topic,seed):
    if part not in ("train","dev") or not 1<=per_topic<=1000: raise ValueError("invalid budget")
    rng=random.Random(seed)
    rows=[]
    for topic in TOPICS:
        seen=set()
        for _ in range(per_topic*100+100):
            row=create(topic,rng)
            key=row["key"]
            if key in seen or partition(key)!=part: continue
            if not verify(topic,row["problem"],row["certificate"]): raise ArithmeticError("invalid certificate")
            seen.add(key)
            row["partition"]=part
            rows.append(row)
            if len(seen)==per_topic: break
        if len(seen)!=per_topic: raise RuntimeError("insufficient data")
    rng.shuffle(rows)
    return rows
