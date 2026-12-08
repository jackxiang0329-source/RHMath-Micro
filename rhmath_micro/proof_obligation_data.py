"""多步证明义务课程：精确中间量与关键条件均须正确，非自由文本证明认证。"""
import hashlib,json
from fractions import Fraction as F
from itertools import product
from math import gcd

FAMILIES=("radical","congruence","covariance","diagonalization","tail","contraction")
TRANSFER=("rational_domain","projection","lp")
def make(f,k):
    if type(k) is not int or not 2<=k<=30:raise ValueError("parameter")
    if f=="radical":
        n=k*(k+1)
        q=f"解实数方程 sqrt(x+{n})=x。依次给出平方后两根的乘积、原方程解的个数、原方程全部实根之和，并证明筛根的必要性。"
        v=(-n,1,k+1)
        # 独立枚举整数根，检查原方程平方和非负条件。
        roots=[x for x in range(-n,n+1) if x*x==x+n]
        valid=[x for x in roots if x>=0]
        assert len(roots)==2 and (roots[0]*roots[1],len(valid),sum(valid))==v
        proof=f"右侧必须非负。平方后得到 x²-x-{n}=0，因式分解为 (x-{k+1})(x+{k})=0。两根乘积 {-n}；负根不满足非负条件，正根代回成立，因此仅一根，和为 {k+1}。"
        level="school"
    elif f=="congruence":
        n=12*k+7
        q=f"在 1 到 {n} 的整数中，求4的倍数个数、4与6的公倍数个数、恰为4或6之一的倍数个数；解释容斥。"
        v=(3*k+1,k,3*k+2)
        assert tuple(sum(p(i) for i in range(1,n+1)) for p in (lambda x:x%4==0,lambda x:x%12==0,lambda x:(x%4==0) != (x%6==0)))==v
        proof=f"4的倍数有 {3*k+1} 个，6的倍数有 {2*k+1} 个。最小公倍数为12，公共部分 {k} 个。恰属一集合须减两次交集，得 {3*k+1}+{2*k+1}-2×{k}={3*k+2}。"
        level="school"
    elif f=="covariance":
        q=f"独立随机变量 X,Y 的方差分别为 {k}、{k+2}。设 U=2X+Y,V=X-3Y。求 Var(U)、Var(V)、Cov(U,V)，并说明独立性具体消除了哪些项。"
        v=(5*k+2,10*k+18,-k-6)
        # 系数矩阵与对角协方差矩阵直接乘积独立复核。
        A=((2,1),(1,-3));D=(k,k+2)
        B=[[sum(A[i][r]*D[r]*A[j][r] for r in range(2)) for j in range(2)] for i in range(2)]
        assert (B[0][0],B[1][1],B[0][1])==v
        proof=f"独立性及有限方差使 Cov(X,Y)=0。故 Var(U)=4×{k}+{k+2}={v[0]}，Var(V)={k}+9×{k+2}={v[1]}。双线性给 Cov(U,V)=2 Var(X)-3 Var(Y)-5 Cov(X,Y)={v[2]}；共享同一变量的项不能消掉。"
        level="university"
    elif f=="diagonalization":
        q=f"实矩阵 A=[[{k},1,0],[0,{k},0],[0,0,{k+1}]]。求 tr(A)、特征值 {k} 的几何重数、最小多项式次数。证明是否可对角化。"
        v=(3*k+1,1,3)
        # 直接用精确矩阵代数，核对最小多项式而非特征多项式猜测。
        import sympy as s
        A=s.Matrix([[k,1,0],[0,k,0],[0,0,k+1]]);N=A-k*s.eye(3);M=A-(k+1)*s.eye(3)
        assert (A.trace(),3-N.rank())==v[:2] and N*N*M==s.zeros(3) and N*M!=s.zeros(3) and N*N!=s.zeros(3)
        proof=f"迹为 {v[0]}。特征值 {k} 的代数重数2，但 A-{k}I 的秩2，故其几何重数1，不能对角化。大小2的Jordan块要求因子 (t-{k})²，另一特征值要求 (t-{k+1})，乘积恰为最小多项式，次数3。"
        level="university"
    elif f=="tail":
        q=f"在 (0,1) Lebesgue概率空间，X_n={k}n·1_{{0<x<1/n}}。求 E|X_n|、阈值 M={k*k} 时尾部期望上确界 sup_n E[|X_n|1_{{|X_n|>M}}]、极限 M→∞ 的该上确界。证明是否一致可积。"
        v=(k,k,k)
        for M in (k*k,k**4,10**6):
            n=M//k+1
            assert k*n>M and F(k*n,n)==k
        proof=f"每项期望为 {k}n/n={k}，故尾期望上界为 {k}。任取有限阈值 M，选择整数 n>M/{k}，指示函数保留全部非零质量，尾期望恰为 {k}。因此所有有限 M 上确界均为 {k}，极限不为0，序列不一致可积。"
        level="graduate"
    elif f=="contraction":
        q=f"在完备实数空间，T(x)=(x+{k})/({k+1})，初值 x_0=0。求不动点、精确 Lipschitz 常数、第三次迭代与不动点之差的绝对值。证明迭代收敛。"
        v=(1,F(1,k+1),F(1,(k+1)**3))
        x=F(0)
        for _ in range(3):x=(x+k)/(k+1)
        assert (F(k,k),F(1,k+1),abs(x-1))==v
        proof=f"解 x=T(x) 得 x=1。任意 x,y 满足 |T(x)-T(y)|=|x-y|/{k+1}，常数 {v[1]} 小于1。完备性及压缩映射定理给唯一不动点；更直接地，x_n-1=(x_0-1)/({k+1})^n，所以误差趋零，第三次为 {v[2]}。"
        level="graduate"
    elif f=="rational_domain":
        q=f"在实数域解 (x²-{k*k})/(x-{k})={2*k}。求被排除点、约分后方程唯一候选根、原方程解的个数。解释为什么不能恢复被排除点。"
        v=(k,k,0)
        assert all(F(x*x-k*k,x-k)==x+k for x in range(-k,k+2) if x!=k)
        proof=f"原分母在 x={k} 为零，必须排除。仅在其余定义域可约分为 x+{k}={2*k}，候选 x={k} 已被排除，原式在该点无定义，所以无解。"
        level="school"
    elif f=="projection":
        q=f"标准欧氏空间上 P=[[1,0],[{k},0]]。求 rank(P)、tr(P)、||P-P^T||_F²，并证明是否为正交投影。"
        v=(1,1,2*k*k)
        import sympy as s
        P=s.Matrix([[1,0],[k,0]]);D=P-P.T
        assert P*P==P and (P.rank(),P.trace(),sum(x*x for x in D))==v
        proof=f"直接乘法给 P²=P，故是投影。第一列非零、第二列零，秩1，迹1。反对称差的非零元素为 ±{k}，Frobenius范数平方 {v[2]}。由于 P≠Pᵀ，它不是正交投影。"
        level="university"
    elif f=="lp":
        q=f"在 (0,1) 上 f_n={k}n·1_{{0<x<1/n²}}。求 ||f_n||_1 在 n={k} 时的值、||f_n||_2² 的极限、逐点极限的 L² 范数。论证是否 L² 收敛。"
        v=(1,k*k,0)
        assert F(k*k,k*k)==1 and all(F((k*n)**2,n*n)==k*k for n in (1,2,7))
        proof=f"固定 x>0 时支集最终不含 x，故逐点极限为0，L²范数0。||f_n||_1={k}/n，在 n={k} 时为1；||f_n||_2²={k*k} 恒定，所以不能 L² 收敛到0。若有其他 L² 极限，L² 收敛推出依测度收敛，与逐点极限的唯一性矛盾。"
        level="graduate"
    else:raise ValueError("family")
    ref=[str(x) for x in v]
    key=hashlib.sha256(q.encode()).hexdigest()
    return dict(key=key,level=level,family=f,question=q,reference=ref,proof=proof)

def dataset():
    groups={"train":[make(f,k) for k in (3,5,8,11) for f in FAMILIES],
            "dev":[make(f,17) for f in FAMILIES],
            "transfer":[make(f,k) for k in (19,23) for f in TRANSFER]}
    allrows=sum(groups.values(),[])
    if len({r["key"] for r in allrows})!=len(allrows):raise ValueError("split overlap")
    if {r["family"] for r in groups["train"]}&{r["family"] for r in groups["transfer"]}:raise ValueError("family overlap")
    return groups
