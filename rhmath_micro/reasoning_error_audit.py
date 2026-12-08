"""对冻结生成结果重评分；不重新生成、不训练、不改变原成绩。"""
import argparse,hashlib,json
from collections import Counter,defaultdict
from fractions import Fraction
from pathlib import Path
from .math_backbone_probe import terminal
from .reasoning_adapt import score
from .reasoning_curriculum import generate

DEV_SHA="79cd88e9aae0716a274d47a0e59ac5b52c85b5da2ef5d6739ce6578f4eeec5ef"
TRAIN_SHA="34810700699edee3db82579fac877c0454ca0bb90ac73e9bfd57f9f1afbdd6be"
WEIGHTS={"answer":"38941efdf1c91ea8688557ccb1e9d522fbb3db89eea949694c5cfad190cbe955","reasoning":"577d233089154ae2c6fbadb9b6e09dcc6f04996964a4bcf73b96ad92a8ae4814"}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def category(raw,expected,truncated):
    strict=score(raw,expected,truncated)["correct"]
    v=terminal(raw)
    match=v is not None and Fraction(v)==Fraction(expected)
    if truncated:return "truncated_with_matching_terminal" if match else "truncated_no_matching_terminal"
    if strict:return "strict_correct"
    if match:return "alternate_format_correct"
    if v is not None:return "parsed_incorrect"
    return "no_recognized_terminal"

def audit(folder,mode):
    folder=Path(folder)
    if sha(folder/"dev.jsonl")!=DEV_SHA or sha(folder/"train.jsonl")!=TRAIN_SHA or sha(folder/"adapter/adapter_model.safetensors")!=WEIGHTS[mode]:raise ValueError("frozen source hash mismatch")
    data=json.loads((folder/"metrics.json").read_text(encoding="utf-8"))
    if data["mode"]!=mode or data["dev_sha256"]!=DEV_SHA or data["weight_sha256"]!=WEIGHTS[mode]:raise ValueError("source metric mismatch")
    expected={r["key"]:r for r in generate("dev",2,20261208)}
    result={}
    for stage in ("before","after"):
        old=data[stage];rows=old["rows"]
        if len(rows)!=16 or {r["key"] for r in rows}!=set(expected):raise ValueError("development identity mismatch")
        counts=Counter();topics=defaultdict(Counter);details=[]
        for r in rows:
            e=expected[r["key"]]
            if r["expected"]!=e["answer"] or r["topic"]!=e["topic"]:raise ValueError("reference mismatch")
            k=category(r["response"],e["answer"],r["truncated"])
            counts[k]+=1;topics[r["topic"]][k]+=1
            details.append(dict(key=r["key"],topic=r["topic"],category=k,tokens=r["tokens"],response_sha256=hashlib.sha256(r["response"].encode()).hexdigest()))
        if counts["strict_correct"]!=old["correct"]:raise RuntimeError("strict historical metric mismatch")
        result[stage]=dict(total=16,original_correct=old["correct"],alternate_correct=counts["alternate_format_correct"],categories=dict(counts),topics={k:dict(v) for k,v in topics.items()},rows=details)
    return result
def main():
    p=argparse.ArgumentParser();p.add_argument("--answer",required=True);p.add_argument("--reasoning",required=True);p.add_argument("--out",required=True);a=p.parse_args()
    r={m:audit(getattr(a,m),m) for m in WEIGHTS}
    out=Path(a.out);out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({m:{s:{k:v for k,v in z.items() if k!="rows"} for s,z in stages.items()} for m,stages in r.items()},ensure_ascii=False),flush=True)
if __name__=="__main__":main()
