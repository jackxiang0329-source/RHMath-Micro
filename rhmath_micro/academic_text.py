"""实用数学文本入口。保守匹配完整题意，暂不声称自由自然语言解析。"""
import json
import re
import unicodedata
from .academic import solve

E=r"([0-9x+*/^() .\-]{1,240})"
R=r"([+-]?\d{1,7}(?:/\d{1,7})?)"
J=r"(\[[0-9,\s\[\]\/\"+\-]{1,2000}\])"

def route(text):
    if not isinstance(text,str) or not 1<=len(text)<=6000:raise ValueError("question length")
    q=unicodedata.normalize("NFKC",text).strip().replace("−","-").rstrip("。?")
    def m(p):return re.fullmatch(p,q)
    def j(x):return json.loads(x)
    r=m(r"求(?:函数)?\s*"+E+r"\s*在\s*\["+R+r"\s*,\s*"+R+r"\]\s*上的定积分")
    if r:return "polynomial_integral",dict(expr=r[1].strip(),a=r[2],b=r[3])
    r=m(r"求(?:函数)?\s*"+E+r"\s*的\s*([1-8])\s*阶导数")
    if r:return "polynomial_derivative",dict(expr=r[1].strip(),order=int(r[2]))
    r=m(r"求方程\s*"+E+r"\s*=\s*0\s*的全部实根")
    if r:return "polynomial_roots",dict(expr=r[1].strip())
    r=m(r"求多项式\s*"+E+r"\s*除以\s*"+E+r"\s*的商和余数")
    if r:return "polynomial_division",dict(numerator=r[1].strip(),denominator=r[2].strip())
    r=m(r"求首项为\s*"+R+r"\s*,\s*公比为\s*"+R+r"\s*的无穷等比级数的和")
    if r:return "rational_series",dict(a=r[1],r=r[2])
    r=m(r"求矩阵\s*"+J+r"\s*的特征多项式")
    if r:return "characteristic_polynomial",dict(matrix=j(r[1]))
    r=m(r"求矩阵\s*"+J+r"\s*的\s*(\d{1,2})\s*次幂")
    if r:return "matrix_power",dict(matrix=j(r[1]),exponent=int(r[2]))
    r=m(r"解线性方程组\s*A="+J+r"\s*,\s*b="+J+r"\s*,\s*Ax=b")
    if r:return "linear_system",dict(matrix=j(r[1]),rhs=j(r[2]))
    r=m(r"求最小二乘解\s*A="+J+r"\s*,\s*b="+J)
    if r:return "least_squares",dict(matrix=j(r[1]),rhs=j(r[2]))
    r=m(r"求转移矩阵\s*"+J+r"\s*的平稳分布")
    if r:return "markov_stationary",dict(matrix=j(r[1]))
    r=m(r"求二次函数\s*f\(x\)=1/2\*x\^T\*A\*x\+b\^T\*x\+c\s*的最小值和最小点\s*,\s*A="+J+r"\s*,\s*b="+J+r"\s*,\s*c="+R)
    if r:return "quadratic_minimum",dict(matrix=j(r[1]),linear=j(r[2]),constant=r[3])
    r=m(r"解初值问题\s*y'\+\("+R+r"\)\*y="+E+r"\s*,\s*y\(0\)="+R)
    if r:return "linear_ode",dict(a=r[1],forcing=r[2].strip(),initial=r[3])
    raise ValueError("unsupported or ambiguous question")

def answer(text):
    try:
        op,p=route(text)
        return solve(op,p)
    except (ValueError,TypeError,ArithmeticError,SyntaxError,RecursionError) as e:
        return dict(status="unverified",source=None,reason=str(e))

def main():
    import argparse
    p=argparse.ArgumentParser();p.add_argument("question");a=p.parse_args()
    print(json.dumps(answer(a.question),ensure_ascii=False))
if __name__=="__main__":main()
