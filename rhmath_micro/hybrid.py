"""数学证书的模型搜索与确定性回退。不得混淆模型成绩和工具成绩。"""
import json
from .certificates import verify as verify_algebra,egcd
from .graph_certificates import verify as verify_graph,valid_graph,maximum_flow
from .preference import parse_answer

GRAPH_TOPICS=("shortest_path","max_flow")

def verify(topic,problem,certificate):
    fn=verify_graph if topic in GRAPH_TOPICS else verify_algebra
    try:
        return bool(fn(topic,problem,certificate))
    except (TypeError,ValueError,IndexError,KeyError,ZeroDivisionError,OverflowError):
        return False

def exact(topic,p):
    """只依赖原题参数。返回通过独立条件验证的证书。"""
    def ints(xs,n):
        return isinstance(xs,list) and len(xs)==n and all(type(x) is int and abs(x)<=10**6 for x in xs)
    if topic=="bezout":
        if not ints(p,2) or not all(x>0 for x in p): raise ValueError("invalid Bezout inputs")
        # 独立执行扩展欧几里得算法。
        a,b=p
        d,s,t=egcd(a,b)
        c=[d,s,t]
    elif topic=="crt":
        if not isinstance(p,list) or len(p)!=3 or not all(ints(z,2) for z in p): raise ValueError("invalid CRT inputs")
        import math
        x,M=0,1
        # 逐次合并同余，不使用生成器保存的 CRT 构造项。
        for m,r in p:
            if m<=1 or not 0<=r<m or math.gcd(M,m)!=1: raise ValueError("invalid moduli")
            k=((r-x)*pow(M,-1,m))%m
            x+=M*k; M*=m
        c=[x,M]
    elif topic=="polynomial":
        if not isinstance(p,list) or len(p)!=2 or not ints(p[0],6) or not ints(p[1],3) or p[1][-1]!=1: raise ValueError("invalid polynomial inputs")
        P,D=p;R=P.copy();Q=[0]*4
        for k in range(3,-1,-1):
            Q[k]=R[k+2]
            for j in range(3): R[k+j]-=Q[k]*D[j]
        c=[Q,R[:2]]
    elif topic=="matrix_inverse":
        if not ints(p,4): raise ValueError("invalid matrix inputs")
        a,b,d,e=p;D=a*e-b*d
        if not D: raise ValueError("singular matrix")
        c=[D,[e,-b,-d,a]]
    elif topic=="shortest_path":
        if not valid_graph(p): raise ValueError("invalid graph")
        # Bellman-Ford 与数据构造器 Dijkstra 路线分开。
        n=p["n"];d=[10**9]*n;prev=[None]*n;d[0]=0
        for _ in range(n-1):
            changed=False
            for u,v,w in p["edges"]:
                if d[u]+w<d[v]:
                    d[v]=d[u]+w;prev[v]=u;changed=True
            if not changed: break
        if any(x==10**9 for x in d): raise ValueError("unreachable vertex")
        path=[n-1]
        while path[-1]!=0:
            if prev[path[-1]] is None or len(path)>=n: raise ArithmeticError("invalid predecessor")
            path.append(prev[path[-1]])
        c={"path":path[::-1],"potential":d}
    elif topic=="max_flow":
        if not valid_graph(p): raise ValueError("invalid graph")
        c=maximum_flow(p)
    else:
        raise ValueError("unknown topic")
    if not verify(topic,p,c): raise ArithmeticError("constructed certificate failed verification")
    return c

def render_verified(topic,p,c):
    """只呈现通过数学条件验证的结论，不复述模型的自由文本。"""
    if not verify(topic,p,c): raise ValueError("unverified certificate")
    if topic=="bezout":
        a,b=p;d,s,t=c
        return f"最大公因数为 {d}。{d} 同时整除 {a} 与 {b}，且 {a}×({s})+{b}×({t})={d}，故由 Bézout 恒等式确定最大公因数。"
    if topic=="crt":
        x,M=c
        return f"最小非负解为 {x}，周期为 {M}。各模数两两互素，乘积为 {M}；逐个核验所得余数为 {[x%m for m,r in p]}。"
    if topic=="polynomial":
        Q,R=c
        return f"商的升幂系数为 {Q}，余数的升幂系数为 {R}。逐项核验 P=DQ+R，且余数次数小于除式次数。"
    if topic=="matrix_inverse":
        D,B=c
        return f"行列式为 {D}，伴随矩阵按行展开为 {B}。已核验 AB=BA={D}I，因此逆矩阵为 B/{D}。"
    if topic=="shortest_path":
        path=c["path"];d=c["potential"]
        return f"最短路径为 {path}，长度为 {d[-1]}。每条边满足势函数差不超过边长；任意路径长度至少为 {d[-1]}，所给路径达到下界。"
    if topic=="max_flow":
        S=set(c["cut"]);v=sum(w for u,z,w in p["edges"] if u in S and z not in S)
        return f"最大流量为 {v}。已检查容量约束、流量守恒及源侧割 {c['cut']} 的容量等于流值，故达到割容量上界。"
    raise ValueError("unknown topic")

def solve(topic,problem,candidates=(),allow_tool=True,max_candidates=8):
    """候选最多八个。生成候选在调用方计量 token；工具回退与模型结果分别标记。"""
    if type(max_candidates) is not int or not 0<=max_candidates<=8: raise ValueError("invalid candidate limit")
    from itertools import islice
    count=0
    for item in islice(candidates,max_candidates):
        count+=1
        if not isinstance(item,dict) or item.get("truncated",False): continue
        cert=parse_answer(item.get("text",""))
        if verify(topic,problem,cert):
            return dict(status="verified_model_candidate",source="model",certificate=cert,
                explanation=render_verified(topic,problem,cert),attempts=count)
    if allow_tool:
        try: cert=exact(topic,problem)
        except (ValueError,ArithmeticError,TypeError,IndexError,KeyError):
            cert=None
        if cert is not None:
            return dict(status="verified_tool_fallback",source="tool",certificate=cert,
                explanation=render_verified(topic,problem,cert),attempts=count)
    return dict(status="unverified",source=None,certificate=None,explanation=None,attempts=count)
