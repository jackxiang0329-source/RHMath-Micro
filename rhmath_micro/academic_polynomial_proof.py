"""精确多变量多项式证明：恒等式、带前提的平方和证书、自动二次型分解。"""
import ast
import sympy as s
from .academic import rational,zero,latex,result

VARS=s.symbols("x y z u v w",real=True)
NAMES={str(x):x for x in VARS}
FIELDS={
 "polynomial_identity":{"left","right"},
 "quadratic_nonnegative":{"expr"},
 "polynomial_nonnegative_certificate":{"goal","nonnegative","equalities","squares","weighted","ideal"},
}

def parse(text):
    if not isinstance(text,str) or not 1<=len(text)<=240:raise ValueError("expression length")
    root=ast.parse(text.strip().replace("^","**"),mode="eval")
    if sum(1 for _ in ast.walk(root))>100:raise ValueError("expression complexity")
    def check(v):
        p=s.Poly(v,*VARS,domain=s.QQ)
        if p.total_degree()>8 or len(p.terms())>160 or any(abs(c.p)>10**35 or c.q>10**35 for c in p.coeffs()):
            raise ValueError("polynomial budget")
        return p.as_expr()
    def visit(n):
        if isinstance(n,ast.Constant) and type(n.value)is int:return rational(n.value)
        if isinstance(n,ast.Name) and n.id in NAMES:return NAMES[n.id]
        if isinstance(n,ast.UnaryOp) and isinstance(n.op,(ast.UAdd,ast.USub)):
            a=visit(n.operand);return -a if isinstance(n.op,ast.USub) else a
        if isinstance(n,ast.BinOp):
            a=visit(n.left)
            if isinstance(n.op,ast.Pow):
                k=n.right
                if not isinstance(k,ast.Constant) or type(k.value)is not int or not 0<=k.value<=8:raise ValueError("power bound")
                if s.Poly(a,*VARS).total_degree()*k.value>8:raise ValueError("degree bound")
                return check(a**k.value)
            b=visit(n.right)
            if isinstance(n.op,ast.Add):return check(a+b)
            if isinstance(n.op,ast.Sub):return check(a-b)
            if isinstance(n.op,ast.Mult):return check(a*b)
            if isinstance(n.op,ast.Div) and b.is_Rational and b!=0:return check(a/b)
        raise ValueError("unsupported expression")
    return visit(root.body)

def bounded_list(v,limit=12):
    if not isinstance(v,list) or len(v)>limit:raise ValueError("list budget")
    return v

def weighted_squares(items):
    out=[]
    for item in bounded_list(items):
        if not isinstance(item,list) or len(item)!=2:raise ValueError("square format [coefficient, expression]")
        c=rational(item[0]);q=parse(item[1])
        if c<0:raise ValueError("negative square coefficient")
        if s.Poly(q,*VARS).total_degree()>4:raise ValueError("square degree")
        out.append((c,q))
    return out

def identity(goal,expr):
    return s.Poly(goal-expr,*VARS,domain=s.QQ).is_zero

def certify(p):
    goal=parse(p["goal"])
    g=[parse(x) for x in bounded_list(p["nonnegative"],6)]
    h=[parse(x) for x in bounded_list(p["equalities"],6)]
    squares=weighted_squares(p["squares"])
    w=bounded_list(p["weighted"],12);ideal=bounded_list(p["ideal"],12)
    total=sum((c*q*q for c,q in squares),s.S.Zero)
    for item in w:
        if not isinstance(item,list) or len(item)!=3:raise ValueError("weighted format [assumption index, coefficient, square]")
        i,c,q=item
        if type(i)is not int or not 0<=i<len(g):raise ValueError("nonnegative assumption index")
        c,q=weighted_squares([[c,q]])[0]
        if s.Poly(q,*VARS).total_degree()*2+s.Poly(g[i],*VARS).total_degree()>12:raise ValueError("product degree")
        total+=g[i]*c*q*q
    for item in ideal:
        if not isinstance(item,list) or len(item)!=2:raise ValueError("ideal format [assumption index, multiplier]")
        i,q=item
        if type(i)is not int or not 0<=i<len(h):raise ValueError("equality index")
        total+=h[i]*parse(q)
    if not identity(goal,total):raise ValueError("certificate identity false")
    out=result("polynomial_nonnegative_certificate",goal,{"exact_identity":True,"nonnegative_square_weights":True,"valid_assumption_indices":True},
        "在给定非负与等式前提下，将目标多项式表示为非负平方项、非负前提乘平方项及等式的多项式倍数之和。精确展开恒等式成立，故目标非负。此证明不声称前提本身成立或可满足。")
    out.update(conclusion_latex=latex(goal)+r"\ge 0",assumptions_latex=[latex(x)+r"\ge 0" for x in g]+[latex(x)+"=0" for x in h],certificate_latex=latex(total))
    return out

def quadratic(p):
    f=parse(p["expr"]);P=s.Poly(f,*VARS,domain=s.QQ)
    if P.total_degree()>2:raise ValueError("quadratic only")
    xs=[x for x in VARS if x in f.free_symbols];n=len(xs);m=n+1
    # f(x)=[x;1]^T M [x;1]，对齐次扩展矩阵做精确对称消元。
    M=s.zeros(m)
    for i,x in enumerate(xs):
        M[i,i]=P.coeff_monomial(x*x)
        M[i,n]=M[n,i]=P.coeff_monomial(x)/2
        for j in range(i):
            M[i,j]=M[j,i]=P.coeff_monomial(x*xs[j])/2
    M[n,n]=P.coeff_monomial(1)
    R=M.copy();terms=[];basis=s.Matrix(xs+[s.S.One])
    for i in range(m):
        d=R[i,i]
        if d<0:raise ValueError("quadratic not globally nonnegative")
        if d==0:
            if any(R[i,j]!=0 for j in range(i+1,m)):raise ValueError("zero pivot has nonzero off-diagonal")
            continue
        col=R[:,i];q=(col.T*basis)[0]/d
        terms.append((d,q))
        R-=col*col.T/d
    if R!=s.zeros(m):raise ArithmeticError("residual matrix not zero")
    total=sum((d*q*q for d,q in terms),s.S.Zero)
    if not identity(f,total):raise ArithmeticError("decomposition identity false")
    out=result("quadratic_nonnegative",f,{"zero_matrix_residual":True,"nonnegative_pivots":all(d>0 for d,q in terms),"exact_polynomial_identity":True},
        "将二次多项式齐次化为对称有理矩阵，经精确平方消元得到非负平方和，核验展开恒等式，故对所有实变量成立。")
    out.update(conclusion_latex=latex(f)+r"\ge 0",certificate_latex=latex(total),squares=[{"coefficient":str(d),"expression_latex":latex(q)} for d,q in terms])
    return out

def solve(op,p):
    if not isinstance(op,str) or op not in FIELDS or not isinstance(p,dict) or set(p)!=FIELDS[op]:raise ValueError("operation fields")
    if op=="polynomial_identity":
        a,b=parse(p["left"]),parse(p["right"])
        if not identity(a,b):raise ValueError("identity false")
        out=result(op,s.S.Zero,{"exact_coefficient_identity":True},"在实数域展开两边，所有单项式系数一致。")
        out["conclusion_latex"]=latex(a)+"="+latex(b)
        return out
    if op=="quadratic_nonnegative":return quadratic(p)
    return certify(p)
