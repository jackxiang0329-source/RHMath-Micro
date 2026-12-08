"""高阶中文白名单路由。只匹配完整题面，不猜测缺失条件。"""
import re,json,unicodedata
from .academic_text import E,R,J
from . import academic_advanced,academic_extended

def route(text):
    if not isinstance(text,str) or not 1<=len(text)<=6000:raise ValueError("question length")
    q=unicodedata.normalize("NFKC",text).strip().replace("−","-").rstrip("。?")
    def m(pattern):return re.fullmatch(pattern,q)
    def j(v):return json.loads(v)
    r=m(r"求有理函数\s*"+E+r"\s*除以\s*"+E+r"\s*在\s*x="+R+r"\s*处的留数")
    if r:return "rational_residue",dict(numerator=r[1].strip(),denominator=r[2].strip(),point=r[3])
    r=m(r"求有理函数\s*"+E+r"\s*除以\s*"+E+r"\s*在\s*\["+R+r"\s*,\s*"+R+r"\]\s*上的定积分")
    if r:return "rational_integral",dict(numerator=r[1].strip(),denominator=r[2].strip(),a=r[3],b=r[4])
    r=m(r"求(?:函数)?\s*"+E+r"\s*在\s*\["+R+r"\s*,\s*"+R+r"\]\s*上的最大值和最小值")
    if r:return "polynomial_extrema",dict(expr=r[1].strip(),a=r[2],b=r[3])
    r=m(r"求矩阵\s*"+J+r"\s*的秩与零空间基")
    if r:return "matrix_nullspace",dict(matrix=j(r[1]))
    r=m(r"求矩阵\s*"+J+r"\s*的有理特征基及对角矩阵")
    if r:return "eigenbasis",dict(matrix=j(r[1]))
    r=m(r"解初值问题\s*y''\+\("+R+r"\)\*y'\+\("+R+r"\)\*y=0,\s*y\(0\)="+R+r",\s*y'\(0\)="+R)
    if r:return "second_order_ode",dict(a=r[1],b=r[2],initial=r[3],derivative=r[4])
    r=m(r"求转移矩阵\s*"+J+r"\s*到状态\s*(\d)\s*的首次到达期望时间\(状态从0编号\)")
    if r:return "markov_hitting_time",dict(matrix=j(r[1]),target=int(r[2]))
    r=m(r"求素数域 GF\((\d{1,3})\) 上升幂系数\s*f="+J+r",\s*g="+J+r"\s*的扩展多项式最大公因式")
    if r:return "finite_field_gcd",dict(p=int(r[1]),f=j(r[2]),g=j(r[3]))
    r=m(r"已知先验概率\s*"+J+r",\s*似然概率\s*"+J+r",\s*求后验概率")
    if r:return "bayes_discrete",dict(priors=j(r[1]),likelihoods=j(r[2]))
    r=m(r"求区间\s*\[0,pi\]\s*上的热方程齐次 Dirichlet 解,\s*扩散系数="+R+r",\s*正弦初值系数="+J)
    if r:return "heat_dirichlet",dict(diffusivity=r[1],coefficients=j(r[2]))
    r=m(r"求等式约束二次规划 f=1/2\*x\^T\*H\*x\+b\^T\*x\+c, Cx=d 的最小点和最小值,\s*H="+J+r",\s*b="+J+r",\s*c="+R+r",\s*C="+J+r",\s*d="+J)
    if r:return "constrained_quadratic",dict(hessian=j(r[1]),linear=j(r[2]),constant=r[3],constraints=j(r[4]),rhs=j(r[5]))
    r=m(r"已知线性递推系数\s*"+J+r",\s*从0开始的初值\s*"+J+r",\s*求 a_(\d{1,2})")
    if r:return "linear_recurrence",dict(coefficients=j(r[1]),initial=j(r[2]),n=int(r[3]))
    r=m(r"离散随机变量取值\s*"+J+r",\s*对应概率\s*"+J+r",\s*求期望和方差")
    if r:return "discrete_moments",dict(values=j(r[1]),probabilities=j(r[2]))
    raise ValueError("unsupported high-level question")

def answer(text):
    try:
        op,p=route(text)
        return (academic_extended if op in academic_extended.FIELDS else academic_advanced).solve(op,p)
    except (ValueError,TypeError,ArithmeticError,SyntaxError,RecursionError):
        return dict(status="unverified",source=None)
