"""成对数学假设辨析：条件变化、结论与独立可核验的数值证据。"""
import argparse,hashlib,json,math,random
from collections import Counter
from fractions import Fraction as F
from pathlib import Path
import sympy as s

TOPICS=("uniform","measure","quotient","independence","spectral","projection")
def digest(obj):
    return hashlib.sha256(json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def make(topic,k,positive):
    if topic not in TOPICS or type(k)is not int or not 2<=k<=80 or type(positive)is not bool:raise ValueError("parameters")
    if topic=="uniform":
        a=F(k,k+1) if positive else F(1)
        q=f"设 f_n(x)=x^n，定义域 [0,{a}]。令 f 为逐点极限。判断 f_n 是否一致收敛于 f，并求 n={k} 时 sup |f_n-f|。"
        value=a**k
        # 对 [0,1) 的上确界为1，端点误差0；不把最大值与上确界混淆。
        if positive:
            x=s.Symbol("x",nonnegative=True);ref=s.maximum(x**k,x,s.Interval(0,s.Rational(a)))
            reason=f"由于 {a}<1，逐点极限恒为0，且单调性给出 sup |f_n-f|=({a})^n→0。因此一致收敛，第{k}项误差为 {value}。"
        else:
            x=s.Symbol("x",nonnegative=True);ref=s.limit(x**k,x,1,dir="-")
            reason=f"逐点极限在 [0,1) 为0，在1为1；误差在 x<1 为 x^n，趋近1时可任意接近1，故每项上确界为1而非最大值。不一致收敛。第{k}项上确界为1。"
        if F(ref)!=value:raise ArithmeticError("uniform supremum")
    elif topic=="measure":
        exponent=0 if positive else 1
        q=f"在 Lebesgue 测度空间 [0,1] 上，令 f_n(x)=n^{exponent}·1_{{0<x<1/n}}。判断极限与积分能否交换（两边均存在），并求 n={k} 时积分 ∫f_n。"
        value=F(k**exponent,k)
        x=s.Symbol("x");ref=s.integrate(s.Integer(k)**exponent,(x,0,s.Rational(1,k)))
        if positive:reason=f"对每个 x，f_n(x)→0，且 0≤f_n≤1，常数1可积。由支配收敛定理，积分趋零，故可交换。第{k}项积分为 1/{k}。"
        else:reason=f"逐点极限为0，但 ∫f_n=n·(1/n)=1，积分极限为1，而极限函数积分为0，故不可交换。第{k}项积分为1。"
        if F(ref)!=value:raise ArithmeticError("measure integral")
    elif topic=="quotient":
        m=2*k;n=2*k+2;mult=n//math.gcd(m,n) if positive else n//math.gcd(m,n)-1
        q=f"拟定义加法群映射 T: Z/{m}Z → Z/{n}Z，T([x])=[{mult}x]。判断它是否良定义。若是，求核的元素数；若否，求代表元 {m} 的像在 0,…,{n-1} 中的余数。"
        well=(mult*m)%n==0
        # 枚举代表元对，独立检查良定义和核。
        reps=all((mult*i)%n==(mult*(i+m))%n for i in range(m))
        if reps!=well or well!=positive:raise ArithmeticError("quotient premise")
        if well:
            value=F(m*math.gcd(mult,n),n)
            ref=sum((mult*i)%n==0 for i in range(m))
            reason=f"代表元相差 {m} 时像的差为 {mult*m}，可被 {n} 整除，故良定义且为同态。条件 {n}|{mult}x 等价于 {n//math.gcd(mult,n)}|x，核大小为 {value}。"
        else:
            value=F((mult*m)%n);ref=(mult*m)%n
            reason=f"0 与 {m} 代表同一剩余类，但拟定义的像分别为0与 {mult*m} mod {n}={value}。二者不同，映射不良定义。"
        if F(ref)!=value:raise ArithmeticError("quotient evidence")
    elif topic=="independence":
        # 任意模数的有限加法群，逐个枚举有限概率空间核对。
        c=k%2
        form="Z" if positive else f"(X+Y) mod {k}"
        q=f"随机变量 X,Y,Z 相互独立且均匀取 0,…,{k-1}。令 A={{X=0}}，B={{Y=0}}，C={{{form}={c}}}。判断 A,B,C 是否相互独立，并求 P(A∩B∩C)。"
        counts=Counter((x==0,y==0,(z if positive else (x+y)%k)==c) for x in range(k) for y in range(k) for z in range(k))
        ref=F(counts[(True,True,True)],k**3);value=F(1,k**3) if positive else F(0 if c else 1,k*k)
        if any(sum(n for v,n in counts.items() if v[i])!=k*k for i in range(3)) or any(sum(n for v,n in counts.items() if v[i] and v[j])!=k for i,j in ((0,1),(0,2),(1,2))):raise ArithmeticError("pairwise")
        if ref!=value or (ref==F(1,k**3))!=positive:raise ArithmeticError("mutual")
        reason=(f"三个事件分别依赖独立变量，各概率1/{k}，故相互独立，交集概率为 {value}。" if positive else f"每个事件概率1/{k}，任意两事件交集概率1/{k*k}，但 A∩B 时 X+Y=0，故三者交集概率为 {value}，不等于1/{k**3}。两两独立不推出相互独立。")
    elif topic=="spectral":
        lam=k;off=0 if positive else 1
        q=f"实矩阵 A=[[{lam},{off},0],[0,{lam},0],[0,0,{lam+1}]]。判断 A 是否在实数域可对角化，并求特征值 {lam} 的几何重数。"
        A=s.Matrix([[lam,off,0],[0,lam,0],[0,0,lam+1]])
        ref=3-(A-lam*s.eye(3)).rank();value=F(2 if positive else 1)
        if F(ref)!=value or A.is_diagonalizable()!=positive:raise ArithmeticError("spectral")
        reason=f"特征值 {lam} 代数重数2，{lam+1} 代数重数1。rank(A-{lam}I)={3-value}，故前者几何重数 {value}。"+("特征空间维数之和3，可对角化。" if positive else "总维数2，不存在3个线性无关特征向量，故不可对角化。")
    else:
        # 同一像空间 span(1,k)，正交投影与斜投影只改变投影方向。
        v=s.Matrix([1,k]);P=(v*v.T)/(1+k*k) if positive else s.Matrix([[1,0],[k,0]])
        q=f"在标准欧氏内积 R² 中，线性算子 P={P.tolist()}。判断 P 是否为正交投影，并求 ||P-Pᵀ||_F²（Frobenius范数的平方）。"
        D=P-P.T;ref=sum(x*x for x in D);value=F(0 if positive else 2*k*k)
        if P*P!=P or (P==P.T)!=positive or P.rank()!=1 or P*v!=v or F(ref)!=value:raise ArithmeticError("projection")
        reason=f"P²=P，像空间为 span(1,{k})，所以是投影。但正交投影还要求 P=Pᵀ。这里 ||P-Pᵀ||_F²={value}，"+("满足自伴性，故为正交投影。" if positive else "不满足自伴性，故不是正交投影。")
    ref=dict(holds=positive,evidence=str(value))
    return dict(topic=topic,pair_id=digest([topic,k]),key=digest([topic,k,positive]),parameter=k,question=q,reference=ref,
      target=reason+"\n结论："+json.dumps(ref,ensure_ascii=False,separators=(",",":")),scope="original paired theorem-assumption curriculum; exact evidence")

def generate(part,per_topic=8,seed=42):
    if part not in ("train","dev") or type(per_topic)is not int or not 1<=per_topic<=12:raise ValueError("partition")
    rng=random.Random(seed);out=[]
    for topic in TOPICS:
        params=rng.sample(range(2,14) if part=="train" else range(20,40),per_topic)
        for k in params:
            out.extend(make(topic,k,p) for p in (True,False))
    rng.shuffle(out)
    if len({r["question"] for r in out})!=len(out):raise ArithmeticError("duplicate question")
    return out

def transfer():
    """三个未训练的无穷维/测度概率家族；作者给出可复核的解析参考，非机器形式证明。"""
    out=[]
    for topic,k in (("weak_l2",3),("compact_l2",5),("uniform_integrability",7)):
        for positive in (True,False):
            if topic=="weak_l2":
                q="在实 Hilbert 空间 ℓ² 中，e_n 为标准正交基，n≥2。令 x_n="+("e_n" if positive else "e_1+e_n")+"。判断 x_n 是否弱收敛到0，并求 lim ⟨x_n,e_1⟩。"
                v=F(0 if positive else 1)
                reason="对任意 y∈ℓ²，y_n→0，故 ⟨e_n,y⟩→0。与 e_1 的内积为0。" if positive else "取测试向量 e_1，内积恒为1，因此不弱收敛到0。"
            elif topic=="compact_l2":
                q="在 ℓ² 上定义有界对角算子 T e_j="+("(1/j)e_j" if positive else "e_j")+"。P_k 为前 k 个坐标上的正交投影。判断 T 是否紧，并求 k=5 时算子范数 ||T(I-P_k)||。"
                v=F(1,6) if positive else F(1)
                reason="对角算子范数是对角元绝对值上确界，因此 ||T(I-P_k)||=1/(k+1)→0，T 是有限秩 TP_k 的范数极限，故紧。" if positive else "T 为恒等算子，标准基的像无范数收敛子列，所以不紧。I-P_k 是非零正交投影，范数1。"
            else:
                q="独立公平抛硬币，A_n 表示前 n 次全为正面。令 X_n="+("(2^n/n)·1_{A_n}" if positive else "2^n·1_{A_n}")+"，n≥1。判断序列 {X_n} 是否一致可积，并求 E|X_7|。"
                v=F(1,7) if positive else F(1)
                reason="P(A_n)=2^{-n}，所以 E|X_n|=1/n→0，即 L¹ 收敛至0；L¹ 收敛序列一致可积。" if positive else "对任意阈值 M，取 2^n>M，则 E[|X_n|1_{|X_n|>M}]=1，因此尾期望不能一致趋零，不一致可积。"
            ref=dict(holds=positive,evidence=str(v))
            out.append(dict(topic=topic,pair_id=digest([topic,k]),key=digest([topic,k,positive]),parameter=k,question=q,reference=ref,target=reason+"\n结论："+json.dumps(ref,ensure_ascii=False,separators=(",",":")),scope="authored analytic transfer reference; independent review pending"))
    return out

def score(raw,reference,truncated=False):
    import re
    out=dict(format_ok=False,condition_correct=False,evidence_correct=False,all_correct=False)
    if truncated or not isinstance(raw,str):return out
    m=re.search(r"(?:^|\n)结论[：:]\s*(\{[^\n]{1,240}\})\s*$",raw)
    if not m:return out
    try:
        def unique(pairs):
            d={}
            for k,v in pairs:
                if k in d:raise ValueError("duplicate")
                d[k]=v
            return d
        r=json.loads(m[1],object_pairs_hook=unique)
        if set(r)!={"holds","evidence"} or type(r["holds"])is not bool or not isinstance(r["evidence"],str) or not re.fullmatch(r"[+-]?\d{1,160}(?:/\d{1,160})?",r["evidence"]):return out
        v=F(r["evidence"])
        out.update(format_ok=True,condition_correct=r["holds"]==reference["holds"],evidence_correct=v==F(reference["evidence"]))
        out["all_correct"]=out["condition_correct"] and out["evidence_correct"]
    except (ValueError,ZeroDivisionError,TypeError):pass
    return out

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",required=True);a=p.parse_args()
    sets={"train":generate("train",8,42),"dev":generate("dev",2,20261208),"transfer":transfer()}
    for field in ("key","pair_id","question"):
        for left,right in (("train","dev"),("train","transfer"),("dev","transfer")):
            if {r[field] for r in sets[left]}&{r[field] for r in sets[right]}:raise ArithmeticError("split overlap "+field)
    for rows in sets.values():
        if not all(score(r["target"],r["reference"])["all_correct"] for r in rows):raise ArithmeticError("target scoring")
    out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    report={}
    for k,v in sets.items():
        raw="".join(json.dumps(r,ensure_ascii=False)+"\n" for r in v).encode()
        (out/(k+".jsonl")).write_bytes(raw)
        report[k]=dict(total=len(v),pairs=len({r["pair_id"] for r in v}),topics=dict(Counter(r["topic"] for r in v)),sha256=hashlib.sha256(raw).hexdigest())
    report["scope"]="original exact-evidence pairs; mathematical reasoning text is authored, not formal proof checked; public developer curriculum"
    (out/"audit.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(report,ensure_ascii=False),flush=True)
if __name__=="__main__":main()
