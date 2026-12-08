"""一般有理线性方程组：仿射解空间或矛盾证书。"""
import re,unicodedata
import sympy as s
from .academic import matrix,vector,zero,result,latex
from .academic_polynomial_proof import parse,VARS,NAMES

FIELDS={"affine_linear_system":{"matrix","rhs"},"linear_equations":{"equations","variables"}}

def from_equations(p):
    names=p["variables"];eqs=p["equations"]
    if not isinstance(names,list) or not 1<=len(names)<=6 or any(not isinstance(x,str) or x not in NAMES for x in names) or len(set(names))!=len(names):
        raise ValueError("explicit distinct variable order")
    if not isinstance(eqs,list) or not 1<=len(eqs)<=6:raise ValueError("equation count")
    xs=[NAMES[x] for x in names];A=[];b=[]
    for eq in eqs:
        if not isinstance(eq,str) or len(eq)>240 or eq.count("=")!=1:raise ValueError("one equation expected")
        l,r=eq.split("=");f=parse(l)-parse(r)
        if f.free_symbols-set(xs):raise ValueError("undeclared variable")
        P=s.Poly(f,*xs,domain=s.QQ)
        if P.total_degree()>1:raise ValueError("nonlinear equation")
        A.append([P.coeff_monomial(x) for x in xs]);b.append(-P.coeff_monomial(1))
    return s.Matrix(A),s.Matrix(b),names

def solve(op,p):
    if op not in FIELDS or not isinstance(p,dict) or set(p)!=FIELDS[op]:raise ValueError("operation fields")
    if op=="linear_equations":A,b,names=from_equations(p)
    else:
        A=matrix(p["matrix"]);b=vector(p["rhs"],A.rows)
        names=[f"x{i+1}" for i in range(A.cols)]
    m,n=A.shape
    R,piv=A.row_join(b).rref()
    rank=A.rank()
    if n in piv:
        # 找到左零空间中的矛盾向量 w：w^T A=0 而 w^T b≠0。
        witness=next((w for w in A.T.nullspace() if (w.T*b)[0]!=0),None)
        if witness is None:raise ArithmeticError("missing inconsistency certificate")
        v=(witness.T*b)[0];witness=witness/v
        out=result(op,s.Tuple(s.Integer(rank),witness),{"left_nullspace":zero(witness.T*A),"contradiction":(witness.T*b)[0]==1},
            "存在行组合系数 w，使 w^T A=0 而 w^T b=1，因此原方程组推出 0=1，无解。依次输出系数矩阵秩和矛盾证书。")
        out.update(solution_kind="inconsistent",variables=names,conclusion_latex=r"\varnothing",witness_latex=latex(witness))
        return out
    free=[j for j in range(n) if j not in piv]
    x0=s.zeros(n,1)
    for i,j in enumerate(piv):x0[j]=R[i,n]
    B=s.zeros(n,len(free))
    for k,j in enumerate(free):
        B[j,k]=1
        for i,jj in enumerate(piv):B[jj,k]=-R[i,j]
    out=result(op,s.Tuple(x0,B),{"particular_residual":zero(A*x0-b),"homogeneous_residual":zero(A*B),"independent":B.rank()==len(free),"dimension":len(free)==n-rank},
        "行最简形给出一个特解及零空间基。全部解为 x=x0+B t，参数 t 任取实向量。核验特解残差、齐次残差、线性无关和秩零化度，确保既无漏解也无多余解。")
    out.update(solution_kind="unique" if not free else "affine",variables=names,rank=rank,nullity=len(free),particular_latex=latex(x0),basis_latex=latex(B))
    return out

def text_answer(question):
    try:
        if not isinstance(question,str) or not 1<=len(question)<=2000:raise ValueError("question length")
        q=unicodedata.normalize("NFKC",question).strip().replace("−","-").rstrip("。?")
        m=re.fullmatch(r"解关于\s*([xyzuvw](?:\s*,\s*[xyzuvw]){0,5})\s*的(?:实数)?线性方程组\s*[:：]\s*([0-9xyzuvw+\-*/^=() ;\s]{1,1440})",q)
        if not m:raise ValueError("unsupported question")
        names=[x.strip() for x in m[1].split(",")];eqs=[x.strip() for x in m[2].split(";")]
        return solve("linear_equations",dict(equations=eqs,variables=names))
    except (ValueError,TypeError,ArithmeticError,SyntaxError,RecursionError):
        return dict(status="unverified",source=None)
