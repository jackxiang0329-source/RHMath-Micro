"""有限马尔可夫链的一般精确结构分析；状态编号从0开始。"""
import sympy as s
from .academic import matrix,vector,zero,result,latex
FIELDS={
    "markov_stationary_family":{"matrix"},
    "markov_hitting_moments":{"matrix","target","initial"},
}
def transition(v):
    P=matrix(v)
    if P.rows!=P.cols or any(x<0 for x in P) or any(sum(P.row(i))!=1 for i in range(P.rows)):
        raise ValueError("row stochastic matrix required")
    return P

def reachable(P,i):
    seen={i}
    for _ in range(P.rows):
        seen|={j for k in seen for j in range(P.rows) if P[k,j]>0}
    return seen

def stationary(P):
    n=P.rows
    reach=[reachable(P,i) for i in range(n)]
    remaining=set(range(n));classes=[]
    while remaining:
        i=min(remaining)
        C=sorted(j for j in reach[i] if i in reach[j])
        remaining-=set(C)
        if all(P[k,j]==0 for k in C for j in range(n) if j not in C):
            classes.append(C)
    cols=[]
    for C in classes:
        m=len(C);Q=P.extract(C,C)
        A=Q.T-s.eye(m)
        A[m-1,:]=s.ones(1,m);b=s.zeros(m,1);b[m-1]=1
        p=A.inv()*b;v=s.zeros(n,1)
        for i,z in zip(C,p):v[i]=z
        cols.append(v)
    if not cols:raise ArithmeticError("no closed communicating class")
    B=s.Matrix.hstack(*cols)
    # 对有限链，全部平稳概率分布恰为闭不可约类的平稳分布凸包。
    # 再检查特征空间维数，闭类支撑不交，故基与凸组合表示均完备。
    checks=dict(stationary=zero(P.T*B-B),normalized=all(sum(v)==1 for v in cols),
      support=all(all(v[i]>0 if i in C else v[i]==0 for i in range(n)) for C,v in zip(classes,cols)),
      independent=B.rank()==len(cols),full_eigenspace=n-(P.T-s.eye(n)).rank()==len(cols))
    out=result("markov_stationary_family",B,checks,"有限链的平稳分布恰为各闭通信类上唯一平稳分布的凸组合。列向量为全部极点，系数非负且总和为1；瞬态状态概率为0。以平稳方程、支撑、归一化及特征空间维数核验完备性。")
    out.update(closed_classes=classes,unique=len(cols)==1,transient_states=sorted(set(range(n))-set().union(*map(set,classes))),family_latex=latex(B)+r"\alpha,\quad\alpha_i\ge0,\quad\sum_i\alpha_i=1")
    return out

def moments(P,target,initial):
    n=P.rows
    if type(target)is not int or not 0<=target<n:raise ValueError("target index")
    w=vector(initial,n)
    if any(x<0 for x in w) or sum(w)!=1:raise ValueError("invalid initial distribution")
    if any(target not in reachable(P,i) for i in range(n)):raise ValueError("finite hitting time for all states not certified")
    ids=[i for i in range(n) if i!=target]
    h=s.zeros(n,1);m=s.zeros(n,1)
    if ids:
        Q=P.extract(ids,ids);M=s.eye(len(ids))-Q;e=s.ones(len(ids),1)
        a=M.inv()*e
        b=M.inv()*(e+2*Q*a)
        for i,x,y in zip(ids,a,b):h[i]=x;m[i]=y
    var=s.Matrix([m[i]-h[i]**2 for i in range(n)])
    mu=(w.T*h)[0];V=(w.T*m)[0]-mu**2
    total=(w.T*var)[0]+sum(w[i]*(h[i]-mu)**2 for i in range(n))
    checks=dict(target_zero=h[target]==m[target]==0,first_moment=all(zero(h[i]-1-(P*h)[i]) for i in ids),
        second_moment=all(zero(m[i]-1-2*(P*h)[i]-(P*m)[i]) for i in ids),
        nonnegative=all(x>=0 for x in h) and all(x>=0 for x in var) and V>=0,total_variance=zero(V-total))
    out=result("markov_hitting_moments",s.Tuple(h,var,mu,V),checks,
        "目标处时间为0。对其余状态进行一步分析，分别解一阶矩 h=1+Qh 与二阶原点矩 m=1+2Qh+Qm；方差为 m-h²。初始分布的全期望及全方差交叉核验。依次输出各状态期望、方差、初始分布下期望及方差。")
    return out

def solve(op,p):
    if not isinstance(op,str) or op not in FIELDS or not isinstance(p,dict) or set(p)!=FIELDS[op]:raise ValueError("operation fields")
    P=transition(p["matrix"])
    return stationary(P) if op=="markov_stationary_family" else moments(P,p["target"],p["initial"])
