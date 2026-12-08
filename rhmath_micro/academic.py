"""受控精确课程求解器：不调用 eval、sympify 用户字符串或执行模型代码。"""
import ast
import json
import re
from fractions import Fraction
import sympy as s

X=s.Symbol("x",real=True)

def rational(v):
    if type(v) is int:
        if abs(v)>10**6: raise ValueError("integer out of range")
        return s.Integer(v)
    if not isinstance(v,str) or not re.fullmatch(r"[+-]?\d{1,7}(?:/\d{1,7})?",v):
        raise ValueError("expected bounded rational")
    f=Fraction(v)
    if abs(f.numerator)>10**6 or f.denominator>10**6:raise ValueError("rational out of range")
    return s.Rational(f.numerator,f.denominator)

def polynomial(text):
    """仅允许 x、整数、加减乘、常数除法、非负整数幂；拒绝隐式乘法。"""
    if not isinstance(text,str) or not 1<=len(text)<=240:raise ValueError("expression length")
    tree=ast.parse(text.replace("^","**"),mode="eval")
    if sum(1 for _ in ast.walk(tree))>80:raise ValueError("expression complexity")
    def visit(n):
        if isinstance(n,ast.Constant):return rational(n.value)
        if isinstance(n,ast.Name) and n.id=="x":return X
        if isinstance(n,ast.UnaryOp) and isinstance(n.op,(ast.USub,ast.UAdd)):
            v=visit(n.operand);return -v if isinstance(n.op,ast.USub) else v
        if isinstance(n,ast.BinOp):
            a=visit(n.left)
            if isinstance(n.op,ast.Pow):
                if not isinstance(n.right,ast.Constant) or type(n.right.value) is not int or not 0<=n.right.value<=12:raise ValueError("power bound")
                k=n.right.value
                if s.Poly(a,X).degree()>0 and s.Poly(a,X).degree()*k>24:raise ValueError("degree bound")
                z=a**k
            else:
                b=visit(n.right)
                if isinstance(n.op,ast.Add):z=a+b
                elif isinstance(n.op,ast.Sub):z=a-b
                elif isinstance(n.op,ast.Mult):z=a*b
                elif isinstance(n.op,ast.Div) and b.is_Rational and b!=0:z=a/b
                else:raise ValueError("unsupported operator")
            z=s.expand(z)
            p=s.Poly(z,X,domain=s.QQ)
            if p.degree()>24 or any(abs(c.p)>10**40 or c.q>10**40 for c in p.all_coeffs()):raise ValueError("polynomial budget")
            return z
        raise ValueError("unsupported expression")
    return visit(tree.body)

def matrix(v):
    if not isinstance(v,list) or not 1<=len(v)<=6 or not all(isinstance(r,list) for r in v):raise ValueError("matrix shape")
    n=len(v[0])
    if not 1<=n<=6 or any(len(r)!=n for r in v):raise ValueError("matrix shape")
    return s.Matrix([[rational(c) for c in row] for row in v])

def vector(v,n):
    if not isinstance(v,list) or len(v)!=n:raise ValueError("vector shape")
    return s.Matrix([rational(c) for c in v])

def zero(v):
    return all(s.cancel(t)==0 for t in v) if isinstance(v,s.MatrixBase) else s.cancel(v)==0

def latex(v):return s.latex(v)
def canonical(v):
    if isinstance(v,s.MatrixBase):return 'Matrix('+str(v.tolist())+')'
    if isinstance(v,s.Tuple):
        return '('+', '.join(canonical(x) for x in v)+(',' if len(v)==1 else '')+')'
    return str(v)
def result(op,answer,checks,explanation):
    if not checks or not all(v is True or v==True for v in checks.values()):raise ArithmeticError("independent condition failed")
    return dict(status="verified",source="symbolic_tool",operation=op,answer_latex=latex(answer),
        answer=canonical(answer),checks={k:bool(v) for k,v in checks.items()},explanation=explanation)

def solve(op,p):
    if not isinstance(p,dict):raise ValueError("parameters must be object")
    fields={
        "polynomial_integral":{"expr","a","b"},
        "polynomial_derivative":{"expr","order"},
        "characteristic_polynomial":{"matrix"},
        "linear_system":{"matrix","rhs"},
        "least_squares":{"matrix","rhs"},
        "markov_stationary":{"matrix"},
        "quadratic_minimum":{"matrix","linear","constant"},
        "linear_ode":{"a","forcing","initial"},
        "polynomial_division":{"numerator","denominator"},
        "polynomial_roots":{"expr"},
        "rational_series":{"a","r"},
        "matrix_power":{"matrix","exponent"},
    }
    if op not in fields or set(p)!=fields[op]:raise ValueError("unknown operation or fields")
    if op=="polynomial_integral":
        f=polynomial(p["expr"]);a,b=rational(p["a"]),rational(p["b"])
        F=s.integrate(f,X);ans=F.subs(X,b)-F.subs(X,a)
        coeff=s.Poly(f,X).as_dict()
        direct=sum(c*(b**(k[0]+1)-a**(k[0]+1))/(k[0]+1) for k,c in coeff.items())
        return result(op,ans,{"antiderivative":zero(s.diff(F,X)-f),"coefficient_sum":zero(ans-direct)},f"原函数为 $ {latex(F)} $；按牛顿—莱布尼茨公式代入上下限。")
    if op=="polynomial_derivative":
        f=polynomial(p["expr"]);n=p["order"]
        if type(n)is not int or not 1<=n<=8:raise ValueError("derivative order")
        ans=s.expand(s.diff(f,X,n))
        direct=sum(c*s.factorial(k[0])/s.factorial(k[0]-n)*X**(k[0]-n) for k,c in s.Poly(f,X).as_dict().items() if k[0]>=n)
        return result(op,ans,{"coefficient_derivative":zero(ans-direct)},"按幂函数求导公式逐项求高阶导数。")
    if op=="polynomial_division":
        f,g=polynomial(p["numerator"]),polynomial(p["denominator"])
        if g==0:raise ValueError("zero divisor")
        q,r=s.div(f,g,X,domain=s.QQ)
        return result(op,s.Tuple(q,r),{"identity":zero(f-g*q-r),"degree":r==0 or s.degree(r,X)<s.degree(g,X)},"商、余数依次给出，核验被除式等于除式乘商加余数，且余数次数小于除式。")
    if op=="polynomial_roots":
        f=polynomial(p["expr"]);P=s.Poly(f,X)
        if not 1<=P.degree()<=2:raise ValueError("only linear or quadratic equations")
        roots=s.solve(f,X)
        # 实变量 x；使用显式判别式避免把无实根误作求解失败。
        if P.degree()==1:expected=1
        else:
            a,b,c=P.all_coeffs();D=b*b-4*a*c
            expected=0 if D<0 else 1 if D==0 else 2
        return result(op,s.Tuple(*roots),{"all_real_roots":len(roots)==expected,"substitution":all(zero(f.subs(X,r)) for r in roots)},"按一次方程或二次方程判别式确定全部实根，再逐根代回。")
    if op=="rational_series":
        a,r=rational(p["a"]),rational(p["r"])
        if abs(r)>=1:raise ValueError("geometric convergence not established")
        ans=a/(1-r)
        return result(op,ans,{"absolute_convergence":abs(r)<1,"fixed_identity":zero((1-r)*ans-a)},"等比级数从首项开始求和，公比绝对值小于 1，故收敛。")
    if op=="linear_ode":
        a=rational(p["a"]);g=polynomial(p["forcing"]);y0=rational(p["initial"])
        # y' + a y = g(x), y(0)=y0. For nonzero a, recursively find polynomial particular solution.
        if a==0:y=s.integrate(g,X)+y0
        else:
            P=s.Poly(g,X);q=s.S.Zero
            if not P.is_zero:
                for k in range(int(P.degree()),-1,-1):
                    c=s.Poly(g-s.diff(q,X)-a*q,X).nth(k)/a
                    q+=c*X**k
            y=q+(y0-q.subs(X,0))*s.exp(-a*X)
        return result(op,y,{"ode_residual":s.simplify(s.diff(y,X)+a*y-g)==0,"initial_value":s.simplify(y.subs(X,0)-y0)==0},"先构造多项式特解，再加齐次解并代入初值；将结果代回原微分方程核验。")
    A=matrix(p["matrix"])
    if op=="linear_system":
        b=vector(p["rhs"],A.rows)
        if A.rows!=A.cols or A.det()==0:raise ValueError("unique square system required")
        x=A.inv()*b
        return result(op,x,{"residual":zero(A*x-b),"unique":A.det()!=0},"系数矩阵非奇异，解唯一；将解代回全部方程。")
    if op=="least_squares":
        b=vector(p["rhs"],A.rows);G=A.T*A
        if G.det()==0:raise ValueError("full column rank required")
        x=G.inv()*A.T*b
        return result(op,x,{"normal_equations":zero(A.T*(A*x-b)),"unique":G.det()!=0},"正规方程 $A^TAx=A^Tb$ 成立；满列秩保证唯一全局最小二乘解。")
    if A.rows!=A.cols:raise ValueError("square matrix required")
    if op=="characteristic_polynomial":
        z=s.Symbol("lambda");ans=A.charpoly(z).as_expr()
        return result(op,ans,{"determinant_identity":zero(ans-(z*s.eye(A.rows)-A).det())},"特征多项式为 $\\det(\\lambda I-A)$，以行列式恒等式交叉核验。")
    if op=="matrix_power":
        n=p["exponent"]
        if type(n)is not int or not 0<=n<=32:raise ValueError("matrix exponent bound")
        ans=A**n;v=s.eye(A.rows)
        for _ in range(n):v=v*A
        return result(op,ans,{"iterative_product":zero(ans-v)},"矩阵幂用重复乘法进行独立核对。")
    if op=="markov_stationary":
        n=A.rows
        if any(v<=0 for v in A) or any(sum(A.row(i))!=1 for i in range(n)):raise ValueError("strictly positive row-stochastic matrix required")
        B=A.T-s.eye(n)
        B[n-1,:]=s.ones(1,n);b=s.zeros(n,1);b[n-1]=1
        pi=B.inv()*b
        return result(op,pi,{"stationarity":zero(A.T*pi-pi),"normalization":sum(pi)==1,"positive":all(v>0 for v in pi)},"严格正的有限行随机矩阵具有唯一平稳分布；核验 $P^T\\pi=\\pi$ 与归一化。")
    if op=="quadratic_minimum":
        b=vector(p["linear"],A.rows);c=rational(p["constant"])
        # f(x)=1/2 x^T A x+b^T x+c
        if A!=A.T or any(A[:i,:i].det()<=0 for i in range(1,A.rows+1)):raise ValueError("positive definite symmetric Hessian required")
        x=-A.inv()*b;v=(x.T*A*x)[0]/2+(b.T*x)[0]+c
        return result(op,s.Tuple(x,v),{"stationary":zero(A*x+b),"positive_definite":all(A[:i,:i].det()>0 for i in range(1,A.rows+1))},"Hessian 对称正定；驻点为唯一全局最小点，依次给出最小点与最小值。")
    raise ValueError("unsupported operation")

def main():
    import argparse
    p=argparse.ArgumentParser();p.add_argument("--request",required=True)
    a=p.parse_args()
    try:
        if len(a.request)>12000:raise ValueError("request too long")
        req=json.loads(a.request)
        if not isinstance(req,dict) or set(req)!={"operation","parameters"}:raise ValueError("invalid request")
        output=solve(req["operation"],req["parameters"])
    except (ValueError,TypeError,ArithmeticError,SyntaxError,RecursionError) as e:
        output=dict(status="unverified",source=None,reason=str(e))
    print(json.dumps(output,ensure_ascii=False))
if __name__=="__main__":main()
