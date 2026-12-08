"""可验证二元奖励和合成偏好对；不是模型采样或 RL 训练。"""
import copy
import hashlib
import json
from .certificates import balanced as algebra_data,verify as algebra_verify
from .graph_certificates import balanced as graph_data,verify as graph_verify

def verifier(row):
    return graph_verify if row["topic"] in ("shortest_path","max_flow") else algebra_verify

def reward(row,cert):
    return int(verifier(row)(row["topic"],row["problem"],cert))

def corrupt(row):
    good=row["certificate"]
    bad=[]
    if isinstance(good,dict):
        for field,values in good.items():
            for i in range(len(values)):
                for delta in (-1,1):
                    v=copy.deepcopy(good);v[field][i]+=delta
                    bad.append(v)
        bad.append({})
    else:
        for i,v in enumerate(good):
            if type(v) is int:
                for delta in (-1,1):
                    b=copy.deepcopy(good);b[i]+=delta;bad.append(b)
            elif isinstance(v,list):
                for j in range(len(v)):
                    b=copy.deepcopy(good);b[i][j]+=1;bad.append(b)
        bad.append([])
    # 合法替代证书不是负样本，例如不同 Bezout 系数。
    seen=set()
    for candidate in bad:
        k=json.dumps(candidate,sort_keys=True,separators=(",",":"))
        if k not in seen and not reward(row,candidate):
            seen.add(k); yield candidate

def pairs(rows):
    result=[]
    for row in rows:
        good=row["certificate"]
        if reward(row,good)!=1: raise ArithmeticError("invalid positive")
        negatives=list(corrupt(row))
        if not negatives: raise ArithmeticError("no negative")
        # 每个问题只保留一个确定性负例，避免简单题重复加权。
        digest=int(hashlib.sha256(row["key"].encode()).hexdigest(),16)
        bad=negatives[digest%len(negatives)]
        if reward(row,bad)!=0: raise ArithmeticError("invalid negative")
        result.append(dict(topic=row["topic"],key=row["key"],problem=row["problem"],
            prompt=row["question"],partition=row["partition"],
            chosen="证书："+json.dumps(good,ensure_ascii=False,separators=(",",":")),
            rejected="证书："+json.dumps(bad,ensure_ascii=False,separators=(",",":")),
            chosen_reward=1,rejected_reward=0,source="verified synthetic certificate perturbation",
            note="certificate validity only; not verified free-text reasoning"))
    return result

def main():
    import argparse
    from pathlib import Path
    p=argparse.ArgumentParser()
    p.add_argument("--out",default="artifacts/reward-data")
    a=p.parse_args()
    out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    report={}
    split_keys={}
    for part,n,seed in (("train",150,42),("dev",50,20261211)):
        graphs=graph_data(part,n,seed)
        rows=algebra_data(part,n,seed)+graphs
        records=pairs(rows)
        split_keys[part]={r["key"] for r in rows}
        if len(split_keys[part])!=len(rows): raise ArithmeticError("duplicate")
        for name,data in (("graphs",graphs),("preferences",records)):
            payload="".join(json.dumps(r,ensure_ascii=False,sort_keys=True)+"\n" for r in data).encode()
            (out/f"{part}-{name}.jsonl").write_bytes(payload)
            report[f"{part}-{name}"]={"count":len(data),"sha256":hashlib.sha256(payload).hexdigest()}
    if split_keys["train"]&split_keys["dev"]: raise ArithmeticError("leakage")
    (out/"manifest.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(json.dumps(report))
if __name__=="__main__": main()
