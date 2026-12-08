"""一元有理不等式精确解集：因式、实根隔离、符号变化和原始定义域。"""
import re,unicodedata
import sympy as s
from .academic import X,polynomial,result,latex

FIELDS={"rational_inequality":{"numerator","denominator","relation"}}
REL={">","<",">=","<="}

def solve(op,p):
    if op not in FIELDS or not isinstance(p,dict) or set(p)!=FIELDS[op]:raise ValueError("operation fields")
    rel=p["relation"]
    if not isinstance(rel,str) or rel not in REL:raise ValueError("relation")
    P=s.Poly(polynomial(p["numerator"]),X,domain=s.QQ)
    Q=s.Poly(polynomial(p["denominator"]),X,domain=s.QQ)
    if Q.is_zero or max(P.degree(),Q.degree())>8:raise ValueError("polynomial budget or zero denominator")
    # 原分母不可约因子保留，绝不先约分后丢失定义域。
    factors={}
    for idx,F in enumerate((P,Q)):
        if F.is_zero:continue
        c,fs=F.factor_list()
        if s.Poly(c*s.prod(f.as_expr()**m for f,m in fs)-F.as_expr(),X).is_zero is not True:
            raise ArithmeticError("factorization identity")
        for f,m in fs:
            q=f.monic();k=q.as_expr()
            if k not in factors:factors[k]=[q,0,0]
            factors[k][idx+1]=m
    roots=[]
    for f,mp,mq in factors.values():
        rr=f.real_roots(multiple=False)
        intervals=f.intervals()
        # 精确有理隔离区间数及重数与显式实代数根交叉核对。
        if len(rr)!=len(intervals) or sorted(m for _,m in rr)!=sorted(m for _,m in intervals):
            raise ArithmeticError("real root enumeration mismatch")
        for r,m in rr:roots.append((r,m*mp,m*mq))
    roots.sort(key=lambda a:a[0])
    if any((a[0]<b[0])!=s.S.true for a,b in zip(roots,roots[1:])):raise ArithmeticError("non-distinct root order")
    # 每个开区间内符号恒定，从正无穷端首项符号开始，
    # 穿过根/极点时按总重数奇偶翻转。零分子单独处理。
    signs=[0]*(len(roots)+1)
    if not P.is_zero:
        signs[-1]=1 if P.LC()*Q.LC()>0 else -1
        for i in range(len(roots)-1,-1,-1):
            _,mp,mq=roots[i]
            signs[i]=signs[i+1]*(-1 if (mp+mq)%2 else 1)
    def allowed(sign):
        return {">":sign>0,"<":sign<0,">=":sign>=0,"<=":sign<=0}[rel]
    endpoints=[-s.oo,*[r for r,_,_ in roots],s.oo]
    pieces=[s.Interval.open(endpoints[i],endpoints[i+1]) for i,sgn in enumerate(signs) if allowed(sgn)]
    for r,mp,mq in roots:
        if mq==0 and (mp>0 or P.is_zero) and allowed(0):pieces.append(s.FiniteSet(r))
    answer=s.Union(*pieces) if pieces else s.S.EmptySet
    # 解集绝不可包含原分母任何实根。
    checks=dict(factorization=True,real_roots_isolated=True,ordered_distinct_roots=True,
        poles_excluded=all(answer.contains(r)==s.S.false for r,_,mq in roots if mq>0),
        sign_propagation=all(signs[i]==signs[i+1]*(-1 if (mp+mq)%2 else 1) for i,(_,mp,mq) in enumerate(roots)))
    out=result(op,answer,checks,"先保留原分母非零条件，精确分解分子和分母并隔离全部实根。按首项符号与过根重数奇偶确定每个区间符号；根据严格或非严格不等式选取区间和零点，始终排除原分母零点。")
    out.update(critical_points=[dict(root_latex=latex(r),numerator_multiplicity=mp,denominator_multiplicity=mq,excluded=mq>0) for r,mp,mq in roots],
        sign_intervals=[dict(left_latex=latex(endpoints[i]),right_latex=latex(endpoints[i+1]),sign=sgn,selected=allowed(sgn)) for i,sgn in enumerate(signs)])
    return out

def text_answer(question):
    try:
        if not isinstance(question,str) or not 1<=len(question)<=1000:raise ValueError("question length")
        q=unicodedata.normalize("NFKC",question).strip().replace("−","-").replace("≥",">=").replace("≤","<=").rstrip("。?")
        e=r"([0-9x+*/^() .\-]{1,240})"
        m=re.fullmatch(r"求实数域不等式\s*"+e+r"\s*除以\s*"+e+r"\s*(>=|<=|>|<)\s*0\s*的解集",q)
        if not m:raise ValueError("unsupported question")
        return solve("rational_inequality",dict(numerator=m[1].strip(),denominator=m[2].strip(),relation=m[3]))
    except (ValueError,TypeError,ArithmeticError,SyntaxError,RecursionError):return dict(status="unverified",source=None)
