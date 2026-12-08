"""保守中文数学路由。完整匹配、受控参数、失败拒答，不执行输入。"""
import json
import re
import unicodedata
from .hybrid import solve
from .exact_solver import solve as solve_basic
from .graph_certificates import valid_graph

INT=r"([+-]?\d{1,7})"
LIST=r"(\[[0-9,+\-\s\[\]]{1,2500}\])"

def normalize_text(text):
    if not isinstance(text,str) or not 1<=len(text)<=4000: raise ValueError("unsupported text length")
    return unicodedata.normalize("NFKC",text).strip().replace("−","-")

def parse_json(value):
    try: return json.loads(value)
    except (ValueError,RecursionError,TypeError) as e: raise ValueError("invalid structured field") from e

def route(text):
    q=normalize_text(text)
    def match(pattern): return re.fullmatch(pattern,q)
    m=match(r"求 gcd\("+INT+r"\s*,\s*"+INT+r"\),并给出整数 s,t 使 "+INT+r"s\+"+INT+r"t=gcd。?")
    if m:
        a,b,c,d=map(int,m.groups())
        if (a,b)!=(c,d) or not 0<a<=10**6 or not 0<b<=10**6: raise ValueError("inconsistent Bezout question")
        return "bezout",[a,b]
    m=match(r"(?:求|计算)\s*"+INT+r"\s*(?:和|与|、)\s*"+INT+r"\s*的最大公约数(?:,并给出[贝裴]祖系数)?[。?]?")
    if m:
        a,b=map(int,m.groups())
        if not 0<a<=10**6 or not 0<b<=10**6: raise ValueError("unsupported gcd domain")
        return "bezout",[a,b]
    m=match(r"求满足 x≡"+INT+r"\s*\(mod "+INT+r"\)、x≡"+INT+r"\s*\(mod "+INT+r"\)、x≡"+INT+r"\s*\(mod "+INT+r"\) 的最小非负整数 x 及解的周期 M。?")
    if m:
        a,m1,b,m2,c,m3=map(int,m.groups())
        return "crt",[[m1,a],[m2,b],[m3,c]]
    m=match(r"按常数项到最高次项的顺序,给定多项式系数 P="+LIST+r"、D="+LIST+r"。求 P 除以 D 的商 Q 和余数 R 的系数列表\(R 保留两项\)。?")
    if not m:
        m=match(r"升幂系数 P\s*=\s*"+LIST+r"\s*,\s*D\s*=\s*"+LIST+r"\s*[;。]\s*求商和余数[。?]?")
    if m: return "polynomial",[parse_json(m[1]),parse_json(m[2])]
    m=match(r"给定矩阵 A="+LIST+r",求非零行列式 D 及整数矩阵 B\(按行展开\),使 AB=BA=D I,并说明逆矩阵。?")
    if not m: m=match(r"求(?:矩阵)?\s*A\s*=\s*"+LIST+r"\s*的逆矩阵[。?]?")
    if m:
        matrix=parse_json(m[1])
        if not isinstance(matrix,list) or len(matrix)!=2 or any(not isinstance(row,list) or len(row)!=2 for row in matrix): raise ValueError("expected 2 by 2 matrix")
        return "matrix_inverse",[v for row in matrix for v in row]
    m=match(r"有向图顶点 0\.\.(\d{1,2}),边 \[起点,终点,长度\] 为 "+LIST+r"。求 0 到 (\d{1,2}) 的最短路径,并给出 path 与整数 potential,证明最优性。?")
    if m:
        n,last=int(m[1])+1,int(m[3]); p={"n":n,"edges":parse_json(m[2])}
        if n-1!=last or not valid_graph(p): raise ValueError("invalid graph")
        return "shortest_path",p
    m=match(r"有向网络顶点 0\.\.(\d{1,2}),边 \[起点,终点,容量\] 为 "+LIST+r"。求 0 到 (\d{1,2}) 的最大流,并给出按边顺序的 flow 与源侧顶点 cut。?")
    if m:
        n,last=int(m[1])+1,int(m[3]);p={"n":n,"edges":parse_json(m[2])}
        if n-1!=last or not valid_graph(p): raise ValueError("invalid network")
        return "max_flow",p
    raise ValueError("unsupported question")

def answer(text):
    try:
        topic,params=route(text)
        result=solve(topic,params,max_candidates=0)
        return dict(topic=topic,**result)
    except (ValueError,TypeError,ArithmeticError,RecursionError):
        # 基础求解器仅接受原有完整白名单模板；保留原标点。
        try:
            value,trace=solve_basic(text)
            return dict(topic="basic",status="verified_tool_fallback",source="tool",certificate=None,answer=value,explanation=trace)
        except (ValueError,TypeError,ArithmeticError,RecursionError):
            return dict(topic=None,status="unverified",source=None,certificate=None,explanation=None)
