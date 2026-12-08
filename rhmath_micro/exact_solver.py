"""白名单题面精确求解，独立于训练答案，不执行输入字符串。"""
from fractions import Fraction
from math import gcd
import re

I=r"([+-]?\d+)"
R=r"([+-]?\d+(?:/\d+)?)"
def solve(q):
    if len(q)>400:
        raise ValueError("question too long")
    def match(p): return re.fullmatch(p,q)
    m=match(r"计算有理数 \("+R+r"\)\+\("+R+r"\)。")
    if m:
        a,b=map(Fraction,m.groups())
        return str(a+b),"有理数通分后相加。"
    m=match(r"求方程组 \("+I+r"\)x\+\("+I+r"\)y="+I+r"，\("+I+r"\)x\+\("+I+r"\)y="+I+r" 的解，按 x,y 顺序输出。")
    if m:
        a,b,e,c,d,f=map(int,m.groups())
        D=a*d-b*c
        if not D: raise ValueError("nonunique system")
        x,y=Fraction(e*d-b*f,D),Fraction(a*f-e*c,D)
        if a*x+b*y!=e or c*x+d*y!=f: raise ArithmeticError("substitution failed")
        return f"{x},{y}",f"克拉默法则：D={D}，Dx={e*d-b*f}，Dy={a*f-e*c}；代回两式验证。"
    m=match(r"设 f\(x\)=\("+I+r"\)x\^2\+\("+I+r"\)x\+1，求 f'\("+I+r"\)。")
    if m:
        a,b,x=map(int,m.groups())
        return str(2*a*x+b),f"导数为 ({2*a})x+({b})，代入 x={x}。"
    m=match(r"计算函数 \("+I+r"\)x\+\("+I+r"\) 从 x="+I+r" 到 x="+I+r" 的定积分。")
    if m:
        a,b,l,r=map(int,m.groups())
        return str(Fraction(r-l)*Fraction(a*l+a*r+2*b,2)),f"线性函数积分等于区间长度乘两端函数值平均：({r-l})×({a*l+b}+{a*r+b})/2。"
    m=match(r"求二阶行列式 \|"+I+r" "+I+r"; "+I+r" "+I+r"\| 的值。")
    if m:
        a,b,c,d=map(int,m.groups())
        return str(a*d-b*c),f"主对角线乘积 {a*d} 减副对角线乘积 {b*c}。"
    m=match(r"求 "+I+r" 模 "+I+r" 的最小正整数乘法逆元。")
    if m:
        a,m=map(int,m.groups())
        if not 2<=m<=10000 or gcd(a,m)!=1: raise ValueError("unsupported inverse")
        x=next(v for v in range(1,m) if a*v%m==1)
        return str(x),f"{a}×{x}={a*x}，除以 {m} 余 1；互素保证唯一。"
    m=match(r"计算组合数 C\("+I+r","+I+r"\)。")
    if m:
        n,k=map(int,m.groups())
        if not 0<=k<=n<=200: raise ValueError("unsupported combination")
        k=min(k,n-k)
        val=1
        for j in range(1,k+1): val=val*(n-j+1)//j
        return str(val),"从 C(n,0)=1 出发逐步使用组合数递推乘积。"
    m=match(r"数列满足 a_1="+I+r"，a_\(k\+1\)=\("+I+r"\)a_k\+\("+I+r"\)，求 a_"+I+r"。")
    if m:
        c,a,b,n=map(int,m.groups())
        if not 1<=n<=100 or max(abs(a),abs(b),abs(c))>100: raise ValueError("unsupported recurrence")
        v=a**(n-1)*c+b*(n-1) if a==1 else a**(n-1)*c+b*Fraction(a**(n-1)-1,a-1)
        return str(v),"迭代展开递推关系，首项贡献与等比数列求和相加。"
    raise ValueError("unsupported question template")
