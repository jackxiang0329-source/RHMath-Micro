"""结构化高阶数学工具：精确数学条件及受控输入，不执行任意表达式。"""
import json
import math
import sympy as s
from .academic import X,rational,polynomial,matrix,vector,zero,latex,result,canonical

FIELDS={
    "rational_residue":{"numerator","denominator","point"},
    "constrained_quadratic":{"hessian","linear","constant","constraints","rhs"},
    "second_order_ode":{"a","b","initial","derivative"},
    "markov_hitting_time":{"matrix","target"},
    "finite_field_gcd":{"p","f","g"},
    "eigenbasis":{"matrix"},
    "bayes_discrete":{"priors","likelihoods"},
    "heat_dirichlet":{"diffusivity","coefficients"},
}

def positive_definite(A):
    return A.rows==A.cols and A==A.T and all(A[:i,:i].det()>0 for i in range(1,A.rows+1))

def solve(op,p):
    if op not in FIELDS or not isinstance(p,dict) or set(p)!=FIELDS[op]:raise ValueError("unknown operation or fields")
    if op=="rational_residue":
        P,Q=polynomial(p["numerator"]),polynomial(p["denominator"])
        a=rational(p["point"])
        if Q==0:raise ValueError("zero denominator")
        # 约去公因式之后，用平移系数找极点阶数。仅精确有理点。
        F=s.cancel(P/Q);num,den=s.fraction(F)
        N=s.Poly(num.subs(X,X+a),X,domain=s.QQ)
        D=s.Poly(den.subs(X,X+a),X,domain=s.QQ)
        m=min(k[0] for k in D.as_dict())
        if m>8:raise ValueError("pole order exceeds budget")
        if m==0:return result(op,s.S.Zero,{"regular_at_point":D.nth(0)!=0},"约分后分母在该点非零，函数正则，留数为零。")
        # N / (D/x^m) 的 Taylor 系数，避免不受控级数展开。
        h=[D.nth(i+m) for i in range(m)]
        coeff=[]
        for k in range(m):coeff.append((N.nth(k)-sum(h[j]*coeff[k-j] for j in range(1,k+1)))/h[0])
        checks={f"coefficient_{k}":zero(sum(h[j]*coeff[k-j] for j in range(k+1))-N.nth(k)) for k in range(m)}
        return result(op,coeff[-1],checks,f"约分后该点为 {m} 阶极点；将 $(x-a)^m f(x)$ 在该点作 Taylor 系数递推，取第 {m-1} 阶系数得到留数。")
    if op=="constrained_quadratic":
        A=matrix(p["hessian"]);C=matrix(p["constraints"]);n=A.rows
        if not positive_definite(A) or C.cols!=n or C.rank()!=C.rows:raise ValueError("positive definite Hessian and independent equality constraints required")
        b=vector(p["linear"],n);d=vector(p["rhs"],C.rows);c=rational(p["constant"])
        K=A.row_join(C.T).col_join(C.row_join(s.zeros(C.rows)))
        z=K.inv()*(-b).col_join(d);x=z[:n,0];lam=z[n:,0]
        value=(x.T*A*x)[0]/2+(b.T*x)[0]+c
        return result(op,s.Tuple(x,value,lam),{"stationarity":zero(A*x+b+C.T*lam),"feasible":zero(C*x-d),"positive_definite":positive_definite(A),"independent_constraints":C.rank()==C.rows},"依次输出最小点、最小值、乘子。等式约束下 KKT 条件成立且 Hessian 正定，故该可行点为唯一全局最小点。")
    if op=="second_order_ode":
        a,b,y0,v0=[rational(p[k]) for k in ("a","b","initial","derivative")]
        D=a*a-4*b
        if D<0:raise ValueError("real characteristic roots only")
        r1=(-a+s.sqrt(D))/2;r2=(-a-s.sqrt(D))/2
        if D==0:y=(y0+(v0-r1*y0)*X)*s.exp(r1*X)
        else:
            c=(v0-r2*y0)/(r1-r2);y=c*s.exp(r1*X)+(y0-c)*s.exp(r2*X)
        return result(op,y,{"ode":s.simplify(s.diff(y,X,2)+a*s.diff(y,X)+b*y)==0,"initial":s.simplify(y.subs(X,0)-y0)==0,"derivative_initial":s.simplify(s.diff(y,X).subs(X,0)-v0)==0},"齐次常系数方程 $y''+ay'+by=0$；根据特征根重数构造通解，再用两个初值确定系数。")
    if op=="markov_hitting_time":
        P=matrix(p["matrix"]);n=P.rows;t=p["target"]
        if P.cols!=n or type(t)is not int or not 0<=t<n or any(v<0 for v in P) or any(sum(P.row(i))!=1 for i in range(n)):raise ValueError("invalid row stochastic matrix")
        # 有限链中每个状态均可到达目标，保证首次到达期望有限。
        reach={t}
        for _ in range(n):
            reach|={i for i in range(n) if any(P[i,j]>0 for j in reach)}
        if len(reach)!=n:raise ValueError("finite hitting time not guaranteed")
        ids=[i for i in range(n) if i!=t];h=s.zeros(n,1)
        if ids:
            Q=P.extract(ids,ids);v=(s.eye(len(ids))-Q).inv()*s.ones(len(ids),1)
            for i,z in zip(ids,v):h[i]=z
        checks={"target_zero":h[t]==0,"reachable":len(reach)==n,"nonnegative":all(x>=0 for x in h)}
        checks.update({f"first_step_{i}":zero(h[i]-1-(P*h)[i]) for i in ids})
        return result(op,h,checks,"目标状态的首次到达时间为零，其余状态满足一步分析方程。有限链每个状态均可达目标，故期望有限；线性方程组给出唯一解。")
    if op=="finite_field_gcd":
        q=p["p"]
        if type(q)is not int or not 2<=q<=997 or not s.isprime(q):raise ValueError("small prime field required")
        def poly(v):
            if not isinstance(v,list) or not 1<=len(v)<=25 or any(type(z)is not int or abs(z)>10**6 for z in v):raise ValueError("integer ascending coefficients required")
            return s.Poly(sum(z*X**i for i,z in enumerate(v)),X,modulus=q)
        f,g=poly(p["f"]),poly(p["g"])
        if f.is_zero and g.is_zero:raise ValueError("both polynomials zero")
        u,v,d=s.gcdex(f,g)
        # gcdex 通常返回首一 gcd，显式核验。
        ok=(u*f+v*g-d).is_zero
        return result(op,s.Tuple(d.as_expr(),u.as_expr(),v.as_expr()),{"bezout":ok,"divides_f":f.rem(d).is_zero,"divides_g":g.rem(d).is_zero,"monic":d.LC()==1},"有限域多项式扩展欧几里得算法；依次输出首一最大公因式和两个 Bézout 系数。所有恒等式均在指定素数域成立。")
    if op=="eigenbasis":
        A=matrix(p["matrix"]);n=A.rows
        if A.cols!=n:raise ValueError("square matrix required")
        char=A.charpoly();roots=s.polys.polytools.ground_roots(char.as_poly())
        if sum(roots.values())!=n:raise ValueError("only rational eigenvalues supported")
        cols=[];diagonal=[]
        for lam,m in sorted(roots.items(),key=lambda z:z[0]):
            V=(A-lam*s.eye(n)).nullspace()
            if len(V)!=m:raise ValueError("not diagonalizable over rationals")
            cols.extend(V);diagonal.extend([lam]*m)
        B=s.Matrix.hstack(*cols);D=s.diag(*diagonal)
        return result(op,s.Tuple(B,D),{"eigenvectors":zero(A*B-B*D),"basis":B.det()!=0,"characteristic":zero(char.as_expr()-s.prod(char.gen-v for v in diagonal))},"依次输出基矩阵及对角矩阵。每个特征值的几何重数等于代数重数；核验 $AB=BD$ 与基矩阵非奇异。")
    if op=="bayes_discrete":
        if not isinstance(p["priors"],list) or not 2<=len(p["priors"])<=20:raise ValueError("prior count")
        n=len(p["priors"]);pri=vector(p["priors"],n);like=vector(p["likelihoods"],n)
        if sum(pri)!=1 or any(x<0 or x>1 for x in list(pri)+list(like)):raise ValueError("invalid probabilities")
        evidence=sum(a*b for a,b in zip(pri,like))
        if evidence==0:raise ValueError("conditioning on zero probability")
        post=s.Matrix([a*b/evidence for a,b in zip(pri,like)])
        return result(op,post,{"normalized":sum(post)==1,"bayes_identity":all(zero(post[i]*evidence-pri[i]*like[i]) for i in range(n))},"使用全概率公式与 Bayes 公式，逐项计算后验概率并核验归一化。")
    if op=="heat_dirichlet":
        k=rational(p["diffusivity"]);cs=p["coefficients"]
        if k<=0 or not isinstance(cs,list) or not 1<=len(cs)<=8:raise ValueError("positive diffusivity and bounded Fourier coefficients required")
        cs=[rational(c) for c in cs];t=s.Symbol("t",real=True)
        # 区间 [0,pi]，齐次 Dirichlet，有限正弦级数初值。
        u=sum(c*s.exp(-k*n*n*t)*s.sin(n*X) for n,c in enumerate(cs,1))
        f=sum(c*s.sin(n*X) for n,c in enumerate(cs,1))
        checks={"pde":s.simplify(s.diff(u,t)-k*s.diff(u,X,2))==0,"left_boundary":u.subs(X,0)==0 if hasattr(u,"subs") else u==0,
            "right_boundary":u.subs(X,s.pi)==0 if hasattr(u,"subs") else u==0,"initial":s.simplify(s.sympify(u).subs(t,0)-f)==0}
        return result(op,s.sympify(u),checks,"在区间 $[0,\\pi]$ 上对有限正弦初值逐模态演化，满足齐次 Dirichlet 边界；直接核验热方程、边界和初值。")
    raise ValueError("unsupported operation")

def main():
    import argparse
    p=argparse.ArgumentParser();p.add_argument("--request",required=True);a=p.parse_args()
    try:
        if len(a.request)>12000:raise ValueError("request too long")
        q=json.loads(a.request)
        if not isinstance(q,dict) or set(q)!={"operation","parameters"}:raise ValueError("request fields")
        r=solve(q["operation"],q["parameters"])
    except (ValueError,TypeError,ArithmeticError,SyntaxError,RecursionError) as e:r=dict(status="unverified",source=None,reason=str(e))
    print(json.dumps(r,ensure_ascii=False))
if __name__=="__main__":main()
