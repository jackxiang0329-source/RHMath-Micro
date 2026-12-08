"""原创依赖式数学推导纠错。每个候选仅植入一个局部错误，后续按显示值计算。"""
import hashlib,json,random
from fractions import Fraction as F
from collections import Counter
import sympy as s

TOPICS=("integral","residue","linear","posterior","markov","optimization")
def key(topic,p):
    return hashlib.sha256(json.dumps([topic,p],separators=(",",":")).encode()).hexdigest()
def spec(topic,a,b,c):
    # 每个函数仅使用题目参数和前面已显示的中间量。
    # final_ref 由独立数学表示计算，核验未损坏的最终答案。
    x=s.Symbol("x")
    if topic=="integral":
        q=f"设 f(x)={b}x²+{c}x+k，区间 [0,{a}] 上的积分等于 {a*a}。求 k。"
        steps=[(f"A={b}*{a}^3/3",lambda v:F(b*a**3,3)),
               (f"B=A+{c}*{a}^2/2",lambda v:v[0]+F(c*a*a,2)),
               (f"k=({a*a}-B)/{a}",lambda v:(a*a-v[1])/a)]
        k=s.Symbol("k");ref=s.solve(s.integrate(b*x*x+c*x+k,(x,0,a))-a*a,k)[0]
    elif topic=="residue":
        q=f"求复函数 (z^5+{b}z²+{c})/(z-{a})^4 在 z={a} 的留数 R。"
        steps=[(f"A=20*{a}²",lambda v:F(20*a*a)),
               ("B=3*A",lambda v:3*v[0]),("R=B/6",lambda v:v[1]/6)]
        ref=s.residue((x**5+b*x*x+c)/(x-a)**4,x,a)
    elif topic=="linear":
        q=f"解方程 {a}x+y={c}、x+{b}y={a+b}，求 L=x+2y。"
        steps=[(f"D={a}*{b}-1",lambda v:F(a*b-1)),
               (f"x=({b}*{c}-{a+b})/D",lambda v:F(b*c-a-b)/v[0]),
               (f"y={c}-{a}*x",lambda v:c-a*v[1]),
               ("L=x+2*y",lambda v:v[1]+2*v[2])]
        ref=(s.Matrix([[1,2]])*s.Matrix([[a,1],[1,b]]).inv()*s.Matrix([c,a+b]))[0]
    elif topic=="posterior":
        q=f"X 等概率取 0 和 {a}。事件 E 的条件概率依次为 1/{b}、1/{c}。求 E 条件下 X 的方差 V。"
        steps=[(f"Z=1/{b}+1/{c}",lambda v:F(1,b)+F(1,c)),
               (f"p=(1/{c})/Z",lambda v:F(1,c)/v[0]),
               (f"m={a}*p",lambda v:a*v[1]),
               (f"V={a}²*p-m²",lambda v:a*a*v[1]-v[2]**2)]
        p=F(b,b+c);ref=a*a*p*(1-p)
    elif topic=="markov":
        q=f"三段独立几何等待时间的成功概率分别为 1/{a}、1/{b}、1/{c}，等待时间含成功步。求总等待时间方差 V。"
        steps=[(f"A={a}*({a}-1)",lambda v:F(a*(a-1))),
               (f"B=A+{b}*({b}-1)",lambda v:v[0]+b*(b-1)),
               (f"V=B+{c}*({c}-1)",lambda v:v[1]+c*(c-1))]
        # 独立吸收链一步分析二阶矩。
        Q=s.Matrix([[1-s.Rational(1,a),s.Rational(1,a),0],[0,1-s.Rational(1,b),s.Rational(1,b)],[0,0,1-s.Rational(1,c)]])
        M=s.eye(3)-Q;u=M.inv()*s.ones(3,1);m=M.inv()*(s.ones(3,1)+2*Q*u);ref=m[0]-u[0]**2
    elif topic=="optimization":
        q=f"实数 x,y 满足 x+y={c}，求 {a}x²+{b}y² 的最小值 V。"
        steps=[(f"D={a}+{b}",lambda v:F(a+b)),
               (f"x={b}*{c}/D",lambda v:F(b*c)/v[0]),
               (f"y={c}-x",lambda v:c-v[1]),
               (f"V={a}*x²+{b}*y²",lambda v:a*v[1]**2+b*v[2]**2)]
        f=a*x*x+b*(c-x)**2;ref=f.subs(x,s.solve(s.diff(f,x),x)[0])
    else:raise ValueError("topic")
    return q,steps,F(ref)

def make(topic,a,b,c,bad):
    q,steps,ref=spec(topic,a,b,c)
    if type(bad)is not int or not 0<=bad<=len(steps):raise ValueError("bad index")
    correct=[]
    for _,fn in steps:correct.append(F(fn(correct)))
    if correct[-1]!=ref:raise ArithmeticError("reference mismatch")
    displayed=[];local=[]
    for i,(expr,fn) in enumerate(steps,1):
        want=F(fn(displayed));value=want+1 if i==bad else want
        displayed.append(value);local.append(want)
    errors=[i for i,(u,v) in enumerate(zip(displayed,local),1) if u!=v]
    if errors!=([bad] if bad else []):raise ArithmeticError("nonunique local error")
    # 数学目标与候选计算都保持显式；不能用后续错误传播计作新局部错误。
    draft="\n".join(f"{i}. {expr} = {value}" for i,((expr,_),value) in enumerate(zip(steps,displayed),1))
    question=q+"\n下面是候选计算链（字母表示之前显示的中间值）：\n"+draft+"\n逐步复核。找第一处局部等式错误（没有则填0），写出该步正确值（没有则填none），再从原题重新计算最终答案。"
    correction=str(correct[bad-1]) if bad else "none"
    # 定位前所有值正确，因此局部修正与真值相同。
    if bad and local[bad-1]!=correct[bad-1]:raise ArithmeticError("correction mismatch")
    if bad:
        reasoning=f"前{bad-1}步成立。第{bad}步应为 {steps[bad-1][0]} = {correction}，而不是 {displayed[bad-1]}。"
    else:reasoning="逐步代入，候选计算链中的局部等式均成立。"
    reasoning+="\n重新计算："+"；".join(f"{expr}={v}" for (expr,_),v in zip(steps,correct))+"。"
    label=dict(error_step=bad,correction=correction,answer=str(ref))
    return dict(topic=topic,key=key(topic,[a,b,c]),params=[a,b,c],question=question,original_question=q,reference=label,
        target=reasoning+"\n结果："+json.dumps(label,ensure_ascii=False,separators=(",",":")),verified_local_errors=errors,
        steps=len(steps),source="original_exact_local_dependencies")

def generate(part,per_topic=16,seed=42):
    if part not in ("train","dev") or type(per_topic)is not int or not 1<=per_topic<=40:raise ValueError("budget")
    rng=random.Random(seed);rows=[];seen=set()
    for topic in TOPICS:
        n=0
        for _ in range(10000):
            if n==per_topic:break
            a=rng.randint(2,7) if part=="train" else rng.randint(14,20)
            b=rng.randint(2,7);c=rng.randint(2,6)
            k=key(topic,[a,b,c])
            if k in seen:continue
            _,steps,_=spec(topic,a,b,c)
            # 每类都含完全正确链和每个位置的局部错误。
            bad=n%(len(steps)+1)
            r=make(topic,a,b,c,bad);seen.add(k);rows.append(r);n+=1
        if n!=per_topic:raise RuntimeError("unique sample budget")
    rng.shuffle(rows)
    return rows
