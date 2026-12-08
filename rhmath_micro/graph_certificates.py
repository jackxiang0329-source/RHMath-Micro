"""图论最优性证书：验证路径-势函数、流-割的弱对偶等号。"""
import hashlib
import json
import random
import heapq
from collections import deque

TOPICS=("shortest_path","max_flow")

def integer(x,lo=0,hi=10**6):
    return type(x) is int and lo<=x<=hi

def valid_graph(p):
    if not isinstance(p,dict) or set(p)!={"n","edges"}: return False
    n=p["n"]; edges=p["edges"]
    if not integer(n,2,30) or not isinstance(edges,list) or not 1<=len(edges)<=n*(n-1): return False
    seen=set()
    for e in edges:
        if not isinstance(e,list) or len(e)!=3: return False
        u,v,w=e
        if not integer(u,0,n-1) or not integer(v,0,n-1) or u==v or not integer(w,1,1000) or (u,v) in seen: return False
        seen.add((u,v))
    return True

def verify(topic,p,cert):
    if not valid_graph(p) or not isinstance(cert,dict): return False
    n=p["n"]; edges=p["edges"]; t=n-1
    if topic=="shortest_path":
        if set(cert)!={"path","potential"}: return False
        path=cert["path"]; d=cert["potential"]
        if not isinstance(path,list) or not 2<=len(path)<=n or not all(integer(x,0,t) for x in path): return False
        if path[0]!=0 or path[-1]!=t or len(set(path))!=len(path): return False
        if not isinstance(d,list) or len(d)!=n or not all(integer(x,-10**6,10**6) for x in d) or d[0]!=0: return False
        weights={(u,v):w for u,v,w in edges}
        steps=list(zip(path,path[1:]))
        if any(e not in weights for e in steps): return False
        # 每条边满足 d[v]-d[u]<=w，故每条 s-t 路径长度至少 d[t]。
        return all(d[v]-d[u]<=w for u,v,w in edges) and sum(weights[e] for e in steps)==d[t]
    if topic=="max_flow":
        if set(cert)!={"flow","cut"}: return False
        f=cert["flow"]; cut=cert["cut"]
        if not isinstance(f,list) or len(f)!=len(edges) or not all(integer(x,0,w) for x,(_,_,w) in zip(f,edges)): return False
        if not isinstance(cut,list) or not 1<=len(cut)<n or not all(integer(x,0,t) for x in cut) or len(set(cut))!=len(cut): return False
        S=set(cut)
        if 0 not in S or t in S: return False
        balance=[0]*n
        for (u,v,w),x in zip(edges,f): balance[u]-=x; balance[v]+=x
        value=balance[t]
        return value>=0 and balance[0]==-value and all(x==0 for x in balance[1:t]) and value==sum(w for u,v,w in edges if u in S and v not in S)
    return False

def shortest(p):
    n=p["n"]; adj=[[] for _ in range(n)]
    for u,v,w in p["edges"]: adj[u].append((v,w))
    d=[10**9]*n; prev=[None]*n; d[0]=0; heap=[(0,0)]
    while heap:
        dist,u=heapq.heappop(heap)
        if dist!=d[u]: continue
        for v,w in adj[u]:
            if dist+w<d[v]:
                d[v]=dist+w; prev[v]=u; heapq.heappush(heap,(d[v],v))
    if any(x==10**9 for x in d): raise ValueError("unreachable vertex")
    path=[n-1]
    while path[-1]!=0: path.append(prev[path[-1]])
    return {"path":path[::-1],"potential":d}

def maximum_flow(p):
    n=p["n"]; edges=p["edges"]; t=n-1
    # 独立 residual edge 索引，支持双向原边。
    adj=[[] for _ in range(n)]; residual=[]; forwards=[]
    def edge(u,v,c):
        i=len(residual); residual.extend([[v,c],[u,0]])
        adj[u].append(i); adj[v].append(i^1); return i
    for u,v,w in edges: forwards.append(edge(u,v,w))
    while True:
        parent=[None]*n; parent[0]=-1; queue=deque([0])
        while queue and parent[t] is None:
            u=queue.popleft()
            for i in adj[u]:
                v,c=residual[i]
                if c>0 and parent[v] is None: parent[v]=i; queue.append(v)
        if parent[t] is None: break
        amount=10**9; v=t
        while v!=0:
            i=parent[v]; amount=min(amount,residual[i][1]); v=residual[i^1][0]
        v=t
        while v!=0:
            i=parent[v]; residual[i][1]-=amount; residual[i^1][1]+=amount; v=residual[i^1][0]
    seen={0}; queue=deque([0])
    while queue:
        u=queue.popleft()
        for i in adj[u]:
            v,c=residual[i]
            if c>0 and v not in seen: seen.add(v);queue.append(v)
    return {"flow":[w-residual[i][1] for (_,_,w),i in zip(edges,forwards)],"cut":sorted(seen)}

def create(topic,rng):
    n=rng.randint(4,8)
    pairs={(i,i+1) for i in range(n-1)}
    others=[(u,v) for u in range(n) for v in range(n) if u!=v and (u,v) not in pairs]
    pairs.update(rng.sample(others,rng.randint(n, min(2*n,len(others)))))
    p={"n":n,"edges":[[u,v,rng.randint(1,30)] for u,v in sorted(pairs)]}
    cert=shortest(p) if topic=="shortest_path" else maximum_flow(p)
    if not verify(topic,p,cert): raise ArithmeticError("invalid constructed certificate")
    # 同一个图在两类题中都归到相同分区。
    group=hashlib.sha256(json.dumps(p,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    partition="dev" if int(group,16)%5==0 else "train"
    if topic=="shortest_path":
        q=f"有向图顶点 0..{n-1}，边 [起点,终点,长度] 为 {p['edges']}。求 0 到 {n-1} 的最短路径，并给出 path 与整数 potential，证明最优性。"
        trace="沿 path 计算长度；逐边检查势函数差不超过边长，且起点势为零、终点势等于路径长度。由沿任意路径求和得到下界，所给路径达到下界。"
    else:
        q=f"有向网络顶点 0..{n-1}，边 [起点,终点,容量] 为 {p['edges']}。求 0 到 {n-1} 的最大流，并给出按边顺序的 flow 与源侧顶点 cut。"
        trace="检查各边容量和中间顶点流守恒；计算源到汇净流量与所给割的正向容量。二者相等，由弱对偶证明最大流最优。"
    return dict(topic=topic,problem=p,key=topic+":"+group,group=group,partition=partition,question=q,certificate=cert,trace=trace)

def balanced(part,n,seed):
    if part not in ("train","dev") or not integer(n,1,1000): raise ValueError("invalid dataset budget")
    rng=random.Random(seed); rows=[]
    for topic in TOPICS:
        seen=set()
        for _ in range(n*100):
            row=create(topic,rng)
            if row["partition"]!=part or row["group"] in seen: continue
            rows.append(row); seen.add(row["group"])
            if len(seen)==n: break
        if len(seen)!=n: raise RuntimeError("not enough graphs")
    rng.shuffle(rows)
    return rows
