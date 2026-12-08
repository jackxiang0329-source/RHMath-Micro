"""精确多步骤课程题；返回数学条件与中间结果，不执行任意代码。"""
import sympy as s
from .academic import X,rational,matrix,vector,zero,result,latex

FIELDS={
 "least_squares_prediction":{"matrix","rhs","predict"},
 "bayes_posterior_moments":{"values","priors","likelihoods"},
 "markov_initial_hitting":{"matrix","target","initial"},
 "triangle_integral":{"terms","a","b"},
}

def solve(op,p):
    if not isinstance(op,str) or op not in FIELDS or not isinstance(p,dict) or set(p)!=FIELDS[op]:raise ValueError("unknown operation or fields")
    if op=="least_squares_prediction":
        A=matrix(p["matrix"]);b=vector(p["rhs"],A.rows);T=matrix(p["predict"])
        if T.cols!=A.cols:raise ValueError("prediction shape")
        G=A.T*A
        if G.det()==0:raise ValueError("full column rank required")
        beta=G.inv()*A.T*b
        e=b-A*beta;pred=T*beta;ss=(e.T*e)[0]
        return result(op,s.Tuple(beta,pred,ss),
            {"normal_equations":zero(A.T*e),"unique":G.det()!=0,"squared_error":ss>=0 and zero(ss-((b.T*b)[0]-(beta.T*G*beta)[0]))},
            f"正规方程解为 $ {latex(beta)} $。残差 $e=b-A\\beta$ 与列空间正交，因此该解唯一最优；预测值为 $T\\beta$，残差平方和为 $e^Te$。依次输出系数、预测值和残差平方和。")
    if op=="bayes_posterior_moments":
        vs=p["values"]
        if not isinstance(vs,list) or not 2<=len(vs)<=20:raise ValueError("distribution size")
        n=len(vs);x=list(vector(vs,n));pri=list(vector(p["priors"],n));lk=list(vector(p["likelihoods"],n))
        if len(set(x))!=n or sum(pri)!=1 or any(v<0 or v>1 for v in pri+lk):raise ValueError("invalid probabilities")
        joint=[a*b for a,b in zip(pri,lk)];z=sum(joint)
        if z==0:raise ValueError("conditioning on zero probability")
        w=[a/z for a in joint];mu=sum(a*b for a,b in zip(w,x));var=sum(a*(b-mu)**2 for a,b in zip(w,x))
        return result(op,s.Tuple(s.Matrix(w),mu,var),
            {"total_probability":z>0,"normalized":sum(w)==1,"bayes":all(zero(a*z-b) for a,b in zip(w,joint)),"variance":var>=0 and zero(var-(sum(a*b*b for a,b in zip(w,x))-mu**2))},
            f"全概率为 $ {latex(z)} $；由 Bayes 公式得到后验分布，再对同一后验分布求期望和中心二阶矩。依次输出后验概率、期望、方差。")
    if op=="markov_initial_hitting":
        P=matrix(p["matrix"]);n=P.rows;t=p["target"];w=vector(p["initial"],n)
        if P.cols!=n or type(t)is not int or not 0<=t<n or any(v<0 for v in P) or any(sum(P.row(i))!=1 for i in range(n)) or any(v<0 for v in w) or sum(w)!=1:raise ValueError("invalid Markov chain or initial distribution")
        reach={t}
        for _ in range(n):reach|={i for i in range(n) if any(P[i,j]>0 for j in reach)}
        if len(reach)!=n:raise ValueError("finite hitting time not certified")
        h=s.zeros(n,1);ids=[i for i in range(n) if i!=t]
        if ids:
            v=(s.eye(len(ids))-P.extract(ids,ids)).inv()*s.ones(len(ids),1)
            for i,z in zip(ids,v):h[i]=z
        avg=(w.T*h)[0]
        return result(op,s.Tuple(h,avg),{"reachable":len(reach)==n,"target_zero":h[t]==0,"first_step":all(zero(h[i]-1-(P*h)[i]) for i in ids),"nonnegative":all(v>=0 for v in h),"weighted_bound":min(h)<=avg<=max(h)},
            f"目标状态首次到达时间为零，其余状态满足一步分析方程。求得各状态期望 $ {latex(h)} $ 后，按初始分布使用全期望公式。")
    if op=="triangle_integral":
        # 三角形 x>=0, y>=0, x/a+y/b<=1；多项式以 [i,j,c] 表示 c*x^i*y^j。
        a,b=rational(p["a"]),rational(p["b"]);terms=p["terms"]
        if a<=0 or b<=0 or not isinstance(terms,list) or not 1<=len(terms)<=30:raise ValueError("invalid triangle or term count")
        y=s.Symbol("y",real=True);f=s.S.Zero;closed=s.S.Zero;seen=set()
        for term in terms:
            if not isinstance(term,list) or len(term)!=3:raise ValueError("term format")
            i,j,c=term
            if type(i)is not int or type(j)is not int or min(i,j)<0 or i+j>8 or (i,j) in seen:raise ValueError("bounded distinct exponents required")
            seen.add((i,j));c=rational(c)
            f+=c*X**i*y**j
            closed+=c*a**(i+1)*b**(j+1)*s.factorial(i)*s.factorial(j)/s.factorial(i+j+2)
        inner=s.integrate(f,(y,0,b*(1-X/a)));ans=s.integrate(s.expand(inner),(X,0,a))
        return result(op,ans,{"triangle_nonempty":a>0 and b>0,"beta_monomial_identity":zero(ans-closed)},
            f"积分域为三角形，先对 $y$ 积分，得到 $ {latex(s.expand(inner))} $，再对 $x$ 积分。以单项式 Beta 积分闭式独立核验。")
    raise ValueError("unsupported operation")
