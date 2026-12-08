"""导出原创数学数据，先核验每一题再写入。"""
import argparse,hashlib,json
from pathlib import Path
from .curriculum_v2 import balanced
from .curriculum import normalize
from .exact_solver import solve

def export(part,count,seed,path):
    records=[]
    for topic,key,q,expected in balanced(part,count,seed):
        answer,trace=solve(q)
        if normalize(answer)!=normalize(expected):
            raise ArithmeticError(f"verification failed: {key}")
        records.append(dict(topic=topic,key=key,question=q,answer=answer,explanation=trace,
            partition=part,source="RHMath-Micro original procedural generator",verification="exact_solver_v1"))
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    payload="".join(json.dumps(r,ensure_ascii=False,sort_keys=True)+"\n" for r in records).encode("utf-8")
    path.write_bytes(payload)
    print(json.dumps(dict(partition=part,seed=seed,count=len(records),verified=len(records),
        sha256=hashlib.sha256(payload).hexdigest(),path=str(path)),ensure_ascii=False))

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--part",choices=["train","dev"],required=True)
    p.add_argument("--per-topic",type=int,default=50)
    p.add_argument("--seed",type=int,default=42)
    p.add_argument("--out",required=True)
    a=p.parse_args()
    export(a.part,a.per_topic,a.seed,a.out)
if __name__=="__main__": main()
