"""原创、精确核验的分步数学监督。评测按参数区间隔离；非秘密盲测。"""
from fractions import Fraction as F
import hashlib,json,random,math
import sympy as s

TOPICS=("calculus","residue","linear_algebra","bayes","markov","number_theory","recurrence","optimization")

def record(topic,params,q,steps,answer,independent):
    a=F(answer);b=F(independent)
    if a!=b:raise ArithmeticError((topic,params,a,b))
    target="\n".join(steps)+f"\n答案：{a}"
    key=hashlib.sha256(json.dumps([topic,params],sort_keys=True).encode()).hexdigest()
    return dict(topic=topic,key=key,params=params,question=q,reasoning=target,answer=str(a),source="original_exact_checked",verified_final=True)

def make(topic,rng,partition):
    # 核心参数训练取2~7，迁移取8~13；不使用既有规划评测、外部证明或私有资料。
    lo,hi=(2,7) if partition=="train" else (8,13)
    a=rng.randint(lo,hi);b=rng.randint(2,6);c=rng.randint(1,5)
    p=[a,b,c];x=s.Symbol("x",real=True)
    if topic=="calculus":
        # 先计算积分，再根据均值条件求参数。
        v=F(a**3,3)+F(b*a*a,2);ans=(F(c*a)-v)/a
        f=x*x+b*x+s.Symbol("k")
        check=s.solve(s.integrate(f,(x,0,a))-c*a,s.Symbol("k"))[0]
        q=(f"设 f(x)=x^2+{b}x+k，在 [0,{a}] 上的积分平均值为 {c}。求 k。"
           if partition=="train" else f"连续函数 x^2+{b}x+k 在区间 0 到 {a} 上的定积分等于 {a*c}。确定常数 k。")
        return record(topic,p,q,[f"积分不含 k 的部分为 {a}^3/3+{b}*{a}^2/2={v}。",f"由积分条件得 {a}k+{v}={a*c}，故 k=({a*c}-{v})/{a}。"],ans,check)
    if topic=="residue":
        # 三阶极点的二次 Taylor 系数。
        ans=F(a*a+b);z=s.Symbol("z");f=(z**4+c*z+b*z*z)/(z-a)**3
        # z^4 的二阶 Taylor 系数 6a^2。
        ans=F(6*a*a+b)
        q=(f"求 (z^4+{b}z^2+{c}z)/(z-{a})^3 在 z={a} 的留数。"
           if partition=="train" else f"在 z={a} 的 Laurent 展开中，(z^4+{b}z^2+{c}z)/(z-{a})^3 的 (z-{a})^(-1) 项系数是多少？")
        return record(topic,p,q,[f"设 g(z)=z^4+{b}z^2+{c}z，三阶极点留数等于 g''({a})/2。",f"g''(z)=12z^2+{2*b}，代入得 (12*{a}^2+{2*b})/2。"],ans,s.residue(f,z,a))
    if topic=="linear_algebra":
        # 不直接问矩阵元素，而求线性泛函作用在解上。
        A=s.Matrix([[a,1],[1,b]]);v=s.Matrix([c,a+b]);det=a*b-1
        u=F(b*c-a-b,det);w=F(a*(a+b)-c,det);ans=2*u-w
        q=(f"实数 x,y 满足 {a}x+y={c}，x+{b}y={a+b}。求 2x-y。"
           if partition=="train" else f"矩阵 [[{a},1],[1,{b}]] 乘列向量 (x,y)^T 等于 ({c},{a+b})^T。计算线性泛函 2x-y 的值。")
        ref=(s.Matrix([[2,-1]])*A.inv()*v)[0]
        return record(topic,p,q,[f"系数行列式为 {a}*{b}-1={det}，非零。",f"消元得到 x={u}，y={w}。",f"所求为 2*({u})-({w})。"],ans,ref)
    if topic=="bayes":
        # 三值后验方差，训练和迁移保持不同数值范围。
        vals=[0,b,a+b];joint=[F(1,6),F(1,6),F(c,12)]
        norm=sum(joint);w=[v/norm for v in joint]
        mu=sum(t*v for t,v in zip(w,vals));sec=sum(t*v*v for t,v in zip(w,vals));ans=sec-mu*mu
        ref=sum(w[i]*w[j]*(vals[i]-vals[j])**2 for i in range(3) for j in range(i))
        q=(f"X 等概率取 0、{b}、{a+b}，事件 E 在三种取值下的条件概率依次为 1/2、1/2、{c}/4。" if c<=4 else "")
        # c=5 时改用合法概率，保持精确分支与独立核验。
        if c>4:return make(topic,rng,partition)
        if partition=="dev":q=f"三个先验概率均为 1/3，X 取值分别是 0,{b},{a+b}；观测到 E 的似然为 1/2,1/2,{c}/4。"
        q+=" 求给定 E 后 X 的方差。"
        return record(topic,p,q,[f"联合概率为 {joint[0]},{joint[1]},{joint[2]}，归一化后为 {w[0]},{w[1]},{w[2]}。",f"后验期望为 {mu}，二阶原点矩为 {sec}。",f"方差等于 {sec}-({mu})^2。"],ans,ref)
    if topic=="markov":
        # 三状态链，两个非吸收状态都可能自循环。
        h1=F(b);h0=F(a)+h1
        m0=F(a*(a-1)+b*(b-1));ans=m0
        Q=s.Matrix([[1-s.Rational(1,a),s.Rational(1,a)],[0,1-s.Rational(1,b)]])
        M=s.eye(2)-Q;h=M.inv()*s.ones(2,1);m=M.inv()*(s.ones(2,1)+2*Q*h)
        q=(f"马尔可夫链0,1,2中，0以1/{a}转移到1否则留在0，1以1/{b}转移到2否则留在1，2吸收。初始在0，求首次到2的时间方差。"
           if partition=="train" else f"从状态0开始，每步以概率1/{a}进入状态1，未进入则停留；状态1每步以概率1/{b}到吸收态2，否则停留。计算总首次到达步数的方差。")
        return record(topic,p,q,[f"两段等待时间由强马尔可夫性质独立，分别服从成功概率 1/{a} 与 1/{b} 的几何分布。",f"均值为 {a}+{b}={h0}，两段方差分别为 {a}*({a}-1) 与 {b}*({b}-1)。",f"总方差为 {a*(a-1)}+{b*(b-1)}。"],ans,m[0]-h[0]**2)
    if topic=="number_theory":
        # 同余方程，模数互素，要求最小非负解。
        m=a;n=a+1;r=b%m;t=c%n
        k=(r-t)%n;ans=r+m*k
        ref=next(i for i in range(m*n) if i%m==r and i%n==t)
        q=(f"求满足 x≡{r} (mod {m})、x≡{t} (mod {n}) 的最小非负整数 x。"
           if partition=="train" else f"整数除以 {m} 余 {r}，除以 {n} 余 {t}。求其最小非负值。")
        return record(topic,p,q,[f"设 x={r}+{m}k。因 {m}≡-1 (mod {n})，所以 k≡{r}-{t} (mod {n})。",f"取 0≤k<{n} 的代表元 k={k}，代回 x={r}+{m}*{k}。"],ans,ref)
    if topic=="recurrence":
        # 递推求和，不只求单项。
        n=b+2;ans=F(c*(a**(n+1)-1),a-1)+F((a**(n+1)-1)//(a-1)-(n+1),a-1)
        vals=[c]
        for _ in range(n):vals.append(a*vals[-1]+1)
        q=(f"数列 u_0={c}，u_(n+1)={a}u_n+1。求从 u_0 到 u_{n} 的和。"
           if partition=="train" else f"已知初值 {c}，每次把上一项乘 {a} 后加1。把第0项至第{n}项相加，结果是多少？")
        return record(topic,p,q,[f"平移 v_n=u_n+1/({a}-1)，则 v_(n+1)={a}v_n。",f"所以 u_n=({c}+1/({a}-1))*{a}^n-1/({a}-1)。",f"等比求和 S=({c}+1/({a}-1))*({a}^{n+1}-1)/({a}-1)-{n+1}/({a}-1)。"],ans,sum(vals))
    # 等式约束二次优化，最优值为带权分配结果。
    ans=F(a*b*c*c,a+b);y=s.Symbol("y",real=True);f=a*x*x+b*(c-x)**2
    ref=s.simplify(f.subs(x,s.solve(s.diff(f,x),x)[0]))
    q=(f"实数 x,y 满足 x+y={c}。求 {a}x^2+{b}y^2 的最小值。"
       if partition=="train" else f"在直线 x+y={c} 上，二次型 {a}x^2+{b}y^2 的全局最小值是多少？")
    return record(topic,p,q,[f"代入 y={c}-x，得到严格凸二次函数。",f"一阶条件为 ({a}+{b})x={b*c}，最优点 x={F(b*c,a+b)}，y={F(a*c,a+b)}。",f"代入目标函数，最小值为 {a}*{b}*{c}^2/({a}+{b})。"],ans,ref)

def generate(partition,per_topic,seed):
    if partition not in ("train","dev") or type(per_topic)is not int or not 1<=per_topic<=32:raise ValueError("budget")
    rng=random.Random(seed);rows=[];keys=set();questions=set()
    for topic in TOPICS:
        n=0
        for _ in range(10000):
            if n==per_topic:break
            r=make(topic,rng,partition)
            if r["key"] in keys or r["question"] in questions:continue
            keys.add(r["key"]);questions.add(r["question"]);rows.append(r);n+=1
        if n!=per_topic:raise RuntimeError("insufficient unique data")
    rng.shuffle(rows)
    return rows
