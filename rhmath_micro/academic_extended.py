"""课程数学的精确综合运算，所有外部表达式仍由受控多项式解析器处理。"""
import sympy as s
from sympy.integrals.rationaltools import ratint
from .academic import X,polynomial,rational,matrix,vector,result,zero,latex

FIELDS={
 "rational_integral":{"numerator","denominator","a","b"},
 "polynomial_extrema":{"expr","a","b"},
 "matrix_nullspace":{"matrix"},
 "linear_recurrence":{"coefficients","initial","n"},
 "discrete_moments":{"values","probabilities"},
}

def solve(op,p):
    if not isinstance(op,str) or op not in FIELDS or not isinstance(p,dict) or set(p)!=FIELDS[op]:
        raise ValueError("unsupported operation or fields")
    if op=="rational_integral":
        P,Q=polynomial(p["numerator"]),polynomial(p["denominator"])
        a,b=rational(p["a"]),rational(p["b"])
        if Q==0 or s.degree(P,X)>8 or s.degree(Q,X)>6:raise ValueError("rational integral budget")
        # 保留原始分母定义域，即使某个零点能够约掉也不自动补定义。
        lo,hi=min(a,b),max(a,b)
        D=s.Poly(Q,X,domain=s.QQ)
        if D.eval(lo)==0 or D.eval(hi)==0 or D.count_roots(lo,hi)!=0:
            raise ValueError("original denominator has a zero on integration interval")
        # 限定分母因子次数，避免高阶代数根和复杂分支。
        _,factors=D.factor_list()
        if any(f.degree()>2 for f,_ in factors):raise ValueError("only linear and quadratic factors")
        F=ratint(P/Q,X,real=True)
        if F.has(s.Integral,s.RootSum) or F.free_symbols-{X}:raise ValueError("unsupported antiderivative")
        # ratint(real=True) 仍可生成 log(x)。在无零点区间内按符号选取连续实对数分支。
        replacements={}
        for node in F.atoms(s.log):
            arg=node.args[0]
            if not arg.is_polynomial(X):raise ValueError("unsupported log argument")
            try:poly=s.Poly(arg,X,domain=s.QQ)
            except (s.PolynomialError,s.CoercionFailed) as e:raise ValueError("unsupported log branch") from e
            if poly.is_zero or poly.eval(lo)==0 or poly.eval(hi)==0 or poly.count_roots(lo,hi)!=0:
                raise ValueError("log branch not certified")
            sign=poly.eval((lo+hi)/2)
            if sign<0:replacements[node]=s.log(-arg)
            elif sign<=0:raise ValueError("log sign not certified")
        F=F.xreplace(replacements)
        if not zero(s.diff(F,X)-P/Q):raise ArithmeticError("antiderivative mismatch")
        u,v=s.simplify(F.subs(X,a)),s.simplify(F.subs(X,b))
        if not all(z.is_real is True and z.is_finite is True for z in (u,v)):raise ValueError("non-real or non-finite endpoint")
        ans=s.simplify(v-u)
        if ans.is_real is not True or ans.is_finite is not True:raise ValueError("non-real integral")
        return result(op,ans,{"original_domain":True,"derivative_identity":True,"real_finite_endpoints":True},
            f"原分母在整个积分区间无零点。实原函数为 $ {latex(F)} $，核验导数恒等式后使用牛顿—莱布尼茨公式。")
    if op=="polynomial_extrema":
        f=polynomial(p["expr"]);a,b=rational(p["a"]),rational(p["b"])
        if a>=b:raise ValueError("nonempty ordered interval required")
        d=s.Poly(s.diff(f,X),X,domain=s.QQ)
        if d.is_zero:raise ValueError("constant function has infinitely many extremizers")
        if d.degree()>7:raise ValueError("critical point budget")
        roots=s.polys.polytools.ground_roots(d)
        if sum(roots.values())!=d.degree():raise ValueError("all critical roots must be rational in this version")
        reconstructed=d.LC()*s.prod((X-r)**m for r,m in roots.items())
        pts=sorted({a,b}|{r for r in roots if a<=r<=b})
        vals=[f.subs(X,r) for r in pts];lo,hi=min(vals),max(vals)
        return result(op,s.Tuple(s.Tuple(*(r for r,v in zip(pts,vals) if v==lo)),lo,s.Tuple(*(r for r,v in zip(pts,vals) if v==hi)),hi),
            {"critical_factorization":zero(d.as_expr()-reconstructed),"critical_points":all(d.eval(r)==0 for r in pts if r not in (a,b))},
            "闭区间连续函数在端点或内部驻点取得极值；完整分解导数后逐点比较函数值。依次输出最小点集合、最小值、最大点集合、最大值。")
    if op=="matrix_nullspace":
        A=matrix(p["matrix"]);cols=A.nullspace();n=A.cols
        B=s.Matrix.hstack(*cols) if cols else s.zeros(n,0)
        rank=A.rank()
        # rref pivot count is the explicit dimension certificate.
        _,pivots=A.rref()
        return result(op,s.Tuple(s.Integer(rank),s.Integer(n-rank),B),
            {"kernel":zero(A*B),"independent":B.rank()==B.cols,"dimension":B.cols==n-len(pivots),"rank":rank==len(pivots)},
            "输出秩、零空间维数及按列排列的零空间基。核验每个基向量属于核、基向量线性无关及秩零化度关系。")
    if op=="linear_recurrence":
        cs,iv,n=p["coefficients"],p["initial"],p["n"]
        if not isinstance(cs,list) or not 1<=len(cs)<=6 or not isinstance(iv,list) or len(iv)!=len(cs) or type(n)is not int or not 0<=n<=60:raise ValueError("recurrence bounds")
        k=len(cs);c=[rational(x) for x in cs];a=[rational(x) for x in iv]
        # a_n = c1 a_(n-1)+...+ck a_(n-k), starting at a_0.
        for j in range(k,n+1):a.append(sum(c[i]*a[j-1-i] for i in range(k)))
        ans=a[n]
        if n<k:other=rational(iv[n])
        else:
            C=s.Matrix([c]+[[s.Integer(j==i) for j in range(k)] for i in range(k-1)])
            other=(C**(n-k+1)*s.Matrix(list(reversed(a[:k]))))[0]
        return result(op,ans,{"companion_matrix":zero(ans-other)},"从下标 0 起逐项递推，并使用伴随矩阵幂独立核验。")
    if op=="discrete_moments":
        vs,ps=p["values"],p["probabilities"]
        if not isinstance(vs,list) or not 1<=len(vs)<=20:raise ValueError("distribution size")
        n=len(vs);x=list(vector(vs,n));w=list(vector(ps,n))
        if len(set(x))!=n or any(v<0 for v in w) or sum(w)!=1:raise ValueError("invalid finite distribution")
        mu=sum(a*b for a,b in zip(x,w));var=sum(b*(a-mu)**2 for a,b in zip(x,w))
        other=sum(w[i]*w[j]*(x[i]-x[j])**2 for i in range(n) for j in range(i))
        return result(op,s.Tuple(mu,var),{"normalized":sum(w)==1,"variance_nonnegative":var>=0,"pairwise_identity":zero(var-other),"second_moment":zero(var-(sum(b*a*a for a,b in zip(x,w))-mu**2))},
            "输出数学期望和方差；用中心二阶矩、二阶原点矩和独立同分布副本的平方差恒等式交叉核验。")
    raise ValueError("unsupported operation")
