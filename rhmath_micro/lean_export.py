"""只从经过独立验证的数值证书生成 Lean 闭合命题，不接受模型代码。"""
import argparse,hashlib,json
from pathlib import Path
from .certificates import balanced
from .graph_certificates import balanced as graphs
from .hybrid import exact,verify

def integer(n):
    if type(n) is not int or abs(n)>10**12: raise ValueError("invalid Lean numeral")
    return f"({n} : Int)"

def nat(n):
    if type(n) is not int or not 0<=n<=10**12: raise ValueError("invalid natural")
    return f"({n} : Nat)"

def eq(a,b): return f"({a} = {b})"
def le(a,b): return f"({a} ≤ {b})"
def lt(a,b): return f"({a} < {b})"
def add(xs): return "("+" + ".join(xs or [integer(0)])+")"
def mul(a,b): return f"({integer(a)} * {integer(b)})"

def proposition(topic,p,c):
    if not verify(topic,p,c): raise ValueError("certificate not verified")
    checks=[]
    z=integer(0)
    if topic=="bezout":
        a,b=p;d,s,t=c
        checks=[eq(f"Nat.gcd {nat(a)} {nat(b)}",nat(d)),eq(add([mul(a,s),mul(b,t)]),integer(d)),lt(z,integer(d))]
    elif topic=="crt":
        x,M=c
        mods=[m for m,r in p]
        checks=[le(z,integer(x)),lt(integer(x),integer(M)),eq(" * ".join(integer(m) for m in mods),integer(M))]
        checks += [eq(f"{integer(x)} % {integer(m)}",integer(r)) for m,r in p]
        checks += [eq(f"Nat.gcd {nat(mods[i])} {nat(mods[j])}",nat(1)) for i in range(3) for j in range(i)]
    elif topic=="polynomial":
        P,D=p;Q,R=c
        checks=[eq(integer(P[i]),add([mul(D[j],Q[i-j]) for j in range(3) if 0<=i-j<4]+[integer(R[i] if i<2 else 0)])) for i in range(6)]
        checks.append(eq(integer(D[-1]),integer(1)))
    elif topic=="matrix_inverse":
        a,b,d,e=p;D,B=c;f,g,h,k=B
        checks=[eq(f"{mul(a,e)} - {mul(b,d)}",integer(D)),f"({integer(D)} ≠ {z})"]
        for lhs,rhs in ((p,B),(B,p)):
            for i in range(2):
                for j in range(2):
                    checks.append(eq(add([mul(lhs[2*i+t],rhs[2*t+j]) for t in range(2)]),integer(D if i==j else 0)))
    elif topic=="shortest_path":
        d=c["potential"];path=c["path"];w={(u,v):w for u,v,w in p["edges"]}
        checks=[eq(integer(d[0]),z)]
        checks += [le(f"{integer(d[v])} - {integer(d[u])}",integer(weight)) for u,v,weight in p["edges"]]
        checks += [eq(add([integer(w[u,v]) for u,v in zip(path,path[1:])]),integer(d[-1]))]
    elif topic=="max_flow":
        f=c["flow"];S=set(c["cut"]);edges=p["edges"];n=p["n"]
        for v,(u,w,cap) in zip(f,edges):
            checks += [le(z,integer(v)),le(integer(v),integer(cap))]
        balances=[add([integer(x) for (u,v,w),x in zip(edges,f) if v==j]+[integer(-x) for (u,v,w),x in zip(edges,f) if u==j]) for j in range(n)]
        checks += [eq(balances[j],z) for j in range(1,n-1)]
        cut=add([integer(w) for u,v,w in edges if u in S and v not in S])
        checks += [eq(balances[-1],cut),eq(f"-{balances[0]}",cut),le(z,cut)]
    else: raise ValueError("unsupported topic")
    return " ∧\n    ".join(checks)

def export(rows,out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    sources=["import Lean\n\nset_option maxHeartbeats 2000000\n"]
    records=[]
    for i,r in enumerate(rows):
        cert=exact(r["topic"],r["problem"])
        name=f"certificate_{i:04d}"
        claim=proposition(r["topic"],r["problem"],cert)
        sources.append(f"theorem {name} :\n    {claim} := by\n  decide\n")
        records.append(dict(name=name,key=r["key"],topic=r["topic"],certificate=cert))
    code="\n".join(sources)
    path=out/"Generated.lean";path.write_text(code,encoding="utf-8")
    manifest=dict(count=len(records),sha256=hashlib.sha256(code.encode()).hexdigest(),records=records,
        scope="closed arithmetic claims only; Python handles structural graph predicates; not full formalization of each general theorem")
    (out/"manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({k:v for k,v in manifest.items() if k!="records"}))
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--per-topic",type=int,default=5)
    p.add_argument("--out",default="artifacts/lean")
    a=p.parse_args()
    if not 1<=a.per_topic<=20: p.error("budget exceeded")
    export(balanced("dev",a.per_topic,20261216)+graphs("dev",a.per_topic,20261216),a.out)
if __name__=="__main__": main()
