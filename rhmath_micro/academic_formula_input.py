"""教材明确公式入口及曲线与横轴的面积；不将面积默认为有符号积分。"""
import ast,re
import sympy as s
from .academic import X,polynomial,rational,result,zero,latex
from . import academic,academic_extended,academic_advanced,academic_linear_general
from .math_notation import normalize

FIELDS={"polynomial_area":{"expr","a","b"}}

def solve(op,p):
    if op not in FIELDS or not isinstance(p,dict) or set(p)!=FIELDS[op]:raise ValueError("operation fields")
    f=polynomial(p["expr"]);a,b=rational(p["a"]),rational(p["b"])
    if a>=b:raise ValueError("ordered interval required")
    P=s.Poly(f,X,domain=s.QQ)
    if P.degree()>8:raise ValueError("degree bound")
    F=s.integrate(f,X)
    if P.is_zero:
        return result(op,s.S.Zero,{"zero_polynomial":True},"被积函数恒为零，面积为零。")
    roots=P.real_roots(multiple=False)
    if len(roots)!=len(P.intervals()):raise ArithmeticError("real root isolation mismatch")
    sign=1 if P.LC()>0 else -1
    signs=[0]*(len(roots)+1);signs[-1]=sign
    for i in range(len(roots)-1,-1,-1):
        signs[i]=signs[i+1]*(-1 if roots[i][1]%2 else 1)
    points=[a,*[r for r,m in roots if a<r<b],b]
    # 端点处根不影响开区间符号；从全实轴符号表取所在区间。
    terms=[];segments=[]
    for l,r in zip(points,points[1:]):
        index=sum(1 for z,m in roots if z<=l)
        sign=signs[index]
        val=s.simplify(sign*(F.subs(X,r)-F.subs(X,l)))
        if val.is_nonnegative is not True:raise ValueError("segment area sign not certified")
        terms.append(val);segments.append(dict(left_latex=latex(l),right_latex=latex(r),sign=sign,area_latex=latex(val)))
    ans=s.simplify(sum(terms))
    out=result(op,ans,{"antiderivative":zero(s.diff(F,X)-f),"real_root_count":len(roots)==len(P.intervals()),"nonnegative_segments":all(v.is_nonnegative is True for v in terms)},
      "隔离全部实根，将积分区间按零点分割。利用首项符号及根的重数确定各段符号，再积分绝对值并相加，不把横轴下方的面积算成负数。")
    out["segments"]=segments
    return out

def rational_parts(expr,variable="x"):
    # 只识别明确的顶层分式；不对原始表达式执行约分。
    code=normalize(expr,variable)
    node=ast.parse(code,mode="eval").body
    if isinstance(node,ast.BinOp) and isinstance(node.op,ast.Div):
        a,b=ast.unparse(node.left),ast.unparse(node.right)
    else:a,b=code,"1"
    if variable!="x":a,b=a.replace(variable,"x"),b.replace(variable,"x")
    polynomial(a);polynomial(b)
    return a,b

R=r"([+-]?\d{1,7}(?:/\d{1,7})?)"
EX=r"([0-9A-Za-z+\-*/^(){}\\ .·×−⁰¹²³⁴⁵⁶⁷⁸⁹]{1,240})"
def text_answer(question):
    try:
        if not isinstance(question,str) or not 1<=len(question)<=1500:raise ValueError("question length")
        q=question.strip().replace("，",",").replace("；",";").replace("：",":").rstrip("。?？")
        # LaTeX 明确积分上下限及 dx。仅单变量；无额外题意时才匹配。
        formula=re.fullmatch(r"(?:求|计算)\s*(.+)",q)
        body=formula[1].strip() if formula else ""
        if body.startswith("$") and body.endswith("$") and not body.startswith("$"):
            body=body[1:-1].strip()
        m=re.fullmatch(r"\\int_\{"+R+r"\}\^\{"+R+r"\}\s*"+EX+r"\s*(?:\\,)?\s*d\s*x",body)
        if m:
            a,b,expr=m[1],m[2],m[3].strip()
            # 数学记号继续交给受控解析器检查。
            num,den=rational_parts(expr)
            if polynomial(den)==1:return academic.solve("polynomial_integral",dict(expr=num,a=a,b=b))
            return academic_extended.solve("rational_integral",dict(numerator=num,denominator=den,a=a,b=b))
        m=re.fullmatch(r"对函数\s*"+EX+r"\s*,\s*从\s*x="+R+r"\s*到\s*x="+R+r"\s*求其曲线下面积",q)
        if m:return solve("polynomial_area",dict(expr=m[1].strip(),a=m[2],b=m[3]))
        m=re.fullmatch(r"求(?:函数|三次函数)\s*"+EX+r"\s*在\s*"+R+r"\s*至\s*"+R+r"\s*之间的积分",q)
        if m:
            if "三次函数" in q and s.degree(polynomial(m[1].strip()),X)!=3:raise ValueError("degree contradicts description")
            return academic.solve("polynomial_integral",dict(expr=m[1].strip(),a=m[2],b=m[3]))
        m=re.fullmatch(r"(?:复函数\s*f\(z\)=|求复函数\s*)"+EX+r"\s*在\s*z="+R+r"\s*(?:的留数是多少|的留数)",q)
        if m:
            num,den=rational_parts(m[1].strip(),"z")
            return academic_advanced.solve("rational_residue",dict(numerator=num,denominator=den,point=m[2]))
        m=re.fullmatch(r"(?:联立求解|解方程组)\s*([0-9xyzuvw+\-*/^=(){}\\ .·×−⁰¹²³⁴⁵⁶⁷⁸⁹]+)\s*(?:以及|,|;)\s*([0-9xyzuvw+\-*/^=(){}\\ .·×−⁰¹²³⁴⁵⁶⁷⁸⁹]+)\s*,\s*(?:按\s*([xyzuvw](?:\s*,\s*[xyzuvw])+)\s*顺序给出解|未知量按\s*([xyzuvw](?:\s*,\s*[xyzuvw])+)\s*排列)",q)
        if m:
            names=[x.strip() for x in (m[3] or m[4]).split(",")]
            p=dict(equations=[m[1].strip(),m[2].strip()],variables=names)
            A,b,_=academic_linear_general.from_equations(p)
            if A.rows==A.cols and A.det()!=0:
                return academic.solve("linear_system",dict(matrix=[[str(x) for x in row] for row in A.tolist()],rhs=[str(x) for x in b]))
            return academic_linear_general.solve("linear_equations",p)
        raise ValueError("unsupported formula question")
    except (ValueError,TypeError,ArithmeticError,SyntaxError,RecursionError):return dict(status="unverified",source=None)
