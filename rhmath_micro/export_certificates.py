"""生成带证明证书的数学数据与来源摘要。"""
import argparse,json,hashlib
from pathlib import Path
from .certificates import balanced,verify

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",default="artifacts/certificates")
    p.add_argument("--train-per-topic",type=int,default=200)
    p.add_argument("--dev-per-topic",type=int,default=50)
    a=p.parse_args()
    out=Path(a.out); out.mkdir(parents=True,exist_ok=True)
    report={}
    keys={}
    for part,n,seed in (("train",a.train_per_topic,42),("dev",a.dev_per_topic,20261210)):
        rows=balanced(part,n,seed)
        keys[part]={r["key"] for r in rows}
        assert len(keys[part])==len(rows)
        for r in rows:
            if not verify(r["topic"],r["problem"],r["certificate"]): raise ArithmeticError("certificate failure")
            r["source"]="RHMath-Micro original procedural certificate generator"
            r["verifier"]="certificate_v1"
        blob="".join(json.dumps(r,ensure_ascii=False,sort_keys=True)+"\n" for r in rows).encode()
        (out/f"{part}.jsonl").write_bytes(blob)
        report[part]={"count":len(rows),"verified":len(rows),"seed":seed,"sha256":hashlib.sha256(blob).hexdigest()}
    if keys["train"]&keys["dev"]: raise ArithmeticError("partition leakage")
    (out/"manifest.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(json.dumps(report))
if __name__=="__main__": main()
