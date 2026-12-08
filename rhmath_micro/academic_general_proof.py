"""低次全局多项式非负性：实根重数判据与精确因式证书，不执行任意代码。"""
import sympy as s
from .academic import result,latex
from .academic_polynomial_proof import parse,VARS,identity

FIELDS={"global_polynomial_nonnegative":{"expr"}}

def solve(op,p):
    if op not in FIELDS or not isinstance(p,dict) or set(p)!=FIELDS[op]:
        raise ValueError("operation fields")
    f=parse(p["expr"])
    xs=[x for x in VARS if x in f.free_symbols]
    if not xs:
        if f<0:raise ValueError("negative constant")
        out=result(op,f,{"constant_nonnegative":True},"常数非负，结论成立。")
        out["conclusion_latex"]=latex(f)+r"\ge 0"
        return out
    P=s.Poly(f,*xs,domain=s.QQ)
    c,fac=P.factor_list()
    if not identity(f,c*s.prod(g.as_expr()**m for g,m in fac)):
        raise ArithmeticError("factor identity")
    if c<=0:raise ValueError("positive factor coefficient required")
    certificates=[]
    for g,m in fac:
        q=g.as_expr()
        if m%2==0:
            certificates.append(dict(factor_latex=latex(q),multiplicity=m,reason="even_power"))
            continue
        # 单变量不可约因子：正首项、偶次数、无实根 => 全实轴严格正。
        if len(q.free_symbols)==1:
            x=next(iter(q.free_symbols));u=s.Poly(q,x,domain=s.QQ)
            if u.LC()>0 and u.degree()%2==0 and u.count_roots(-s.oo,s.oo)==0:
                certificates.append(dict(factor_latex=latex(q),multiplicity=m,reason="positive_no_real_roots"))
                continue
        # 多变量二次因子：精确平方和证书，不基于抽样。
        if g.total_degree()<=2:
            from .academic_polynomial_proof import quadratic
            try:
                cert=quadratic({"expr":str(q)})
                certificates.append(dict(factor_latex=latex(q),multiplicity=m,reason="quadratic_squares",squares=cert["squares"]))
                continue
            except (ValueError,ArithmeticError):
                pass
        raise ValueError("nonnegativity not established for odd-multiplicity factor")
    out=result(op,f,{"exact_factorization":True,"positive_coefficient":True,"every_factor_certified":True},
        "精确因式分解后，偶次幂非负；其余因子由实根计数判据或二次平方和证明非负。所有因子的乘积非负。失败仅表示本算法未能证明，不代表命题为假。")
    out.update(conclusion_latex=latex(f)+r"\ge 0",factorization_latex=latex(s.Mul(c,*(s.Pow(g.as_expr(),m,evaluate=False) for g,m in fac),evaluate=False)),factors=certificates)
    return out
