"""受控中文证明和组合计算入口。完整匹配，拒绝遗漏前提或多重请求。"""
import re,json,unicodedata
from .academic_text import J,R
from . import academic_polynomial_proof as proof,academic_composite as composite,academic_general_proof as general

E=r"([0-9xyzuvw+*/^() .\-]{1,240})"

def route(question):
    if not isinstance(question,str) or not 1<=len(question)<=6000:raise ValueError("question length")
    q=unicodedata.normalize("NFKC",question).strip().replace("−","-").rstrip("。?")
    def m(p):return re.fullmatch(p,q)
    def j(v):return json.loads(v)
    r=m(r"证明(?:对任意实数)?\s*"+E+r"\s*(?:>=|≥)\s*0")
    if r:return "quadratic_nonnegative",dict(expr=r[1].strip())
    r=m(r"证明恒等式\s*"+E+r"\s*=\s*"+E)
    if r:return "polynomial_identity",dict(left=r[1].strip(),right=r[2].strip())
    r=m(r"求最小二乘系数、预测值及残差平方和,\s*A="+J+r",\s*b="+J+r",\s*预测矩阵 T="+J)
    if r:return "least_squares_prediction",dict(matrix=j(r[1]),rhs=j(r[2]),predict=j(r[3]))
    r=m(r"已知随机变量取值\s*"+J+r",\s*先验概率\s*"+J+r",\s*似然概率\s*"+J+r",\s*求后验分布、期望和方差")
    if r:return "bayes_posterior_moments",dict(values=j(r[1]),priors=j(r[2]),likelihoods=j(r[3]))
    r=m(r"求转移矩阵\s*"+J+r",\s*初始分布\s*"+J+r"\s*到状态\s*(\d)\s*的各状态及加权首次到达期望时间\(状态从0编号\)")
    if r:return "markov_initial_hitting",dict(matrix=j(r[1]),initial=j(r[2]),target=int(r[3]))
    r=m(r"求三角形 x>=0,y>=0,x/a\+y/b<=1 上多项式的二重积分,\s*a="+R+r",\s*b="+R+r",\s*单项式\[i,j,c\]="+J)
    if r:return "triangle_integral",dict(a=r[1],b=r[2],terms=j(r[3]))
    raise ValueError("unsupported proof or composite question")

def answer(q):
    try:
        op,p=route(q)
        if op=="quadratic_nonnegative":
            try:return proof.solve(op,p)
            except (ValueError,ArithmeticError):return general.solve("global_polynomial_nonnegative",p)
        return (proof if op in proof.FIELDS else composite).solve(op,p)
    except (ValueError,TypeError,ArithmeticError,SyntaxError,RecursionError):
        return dict(status="unverified",source=None)
