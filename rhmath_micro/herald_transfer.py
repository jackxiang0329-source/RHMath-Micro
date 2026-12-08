"""已训练证明权重的新模块迁移评测；只验证，不再训练。"""
import argparse,hashlib,json,tempfile
from collections import Counter
from pathlib import Path
from .herald_verified import prepare,verify,DATA_SHA
from .herald_audit import FIELDS
from .herald_adapt import load,evaluate
from .compare import BASES
WEIGHT_SHA="52b26ca59a1b3769d69cddffbe19c86c48cc6418f32f3edf8f79522a25ab71a3"
def select(rows,old,cap=4):
    keys={r["statement_sha256"] for r in old};modules={r["module_group"] for r in old};ids={r["id"] for r in old}
    result=[];counts=Counter()
    for raw in rows:
        r=prepare(raw)
        if not r or r["partition"]!="dev" or r["id"] in ids or r["statement_sha256"] in keys or r["module_group"] in modules or counts[r["topic"]]>=cap:continue
        keys.add(r["statement_sha256"]);modules.add(r["module_group"]);ids.add(r["id"]);counts[r["topic"]]+=1;result.append(r)
    return result
def main():
    p=argparse.ArgumentParser();p.add_argument("--input",required=True);p.add_argument("--source",required=True);p.add_argument("--adapter",required=True);p.add_argument("--mathlib",required=True);p.add_argument("--out",required=True);a=p.parse_args()
    import pyarrow.parquet as pq
    path=Path(a.input)
    if path.stat().st_size>100_000_000 or hashlib.sha256(path.read_bytes()).hexdigest()!=DATA_SHA:raise ValueError("source digest")
    tr,dev=load(a.source)
    adapter=Path(a.adapter)/"adapter"
    if hashlib.sha256((adapter/"adapter_model.safetensors").read_bytes()).hexdigest()!=WEIGHT_SHA:raise ValueError("weight digest")
    f=pq.ParquetFile(path);candidates=select((r for b in f.iter_batches(batch_size=128,columns=FIELDS) for r in b.to_pylist()),tr+dev)
    rows=[];attempts=[];counts=Counter()
    with tempfile.TemporaryDirectory() as d:
        for r in candidates:
            if counts[r["topic"]]>=2:continue
            v=verify(r,r["proof"],a.mathlib,Path(d)/"Goal.lean")
            attempts.append(dict(id=r["id"],topic=r["topic"],status=v["status"]))
            if v["status"]=="verified":rows.append(r);counts[r["topic"]]+=1
    report=dict(candidate_count=len(candidates),selected=len(rows),topics=dict(counts),attempts=attempts,ids=[r["id"] for r in rows],scope="new public formal goals, complete import-group disjoint from original 65 admitted rows; shared individual modules possible; no training, no natural-language certification")
    print(json.dumps(report,ensure_ascii=False),flush=True)
    out=Path(a.out);out.parent.mkdir(parents=True,exist_ok=True)
    if len(rows)<7 or len(counts)<4:
        report["status"]="insufficient_eligible_goals";out.write_text(json.dumps(report,ensure_ascii=False,indent=2));return
    import torch
    from transformers import AutoModelForCausalLM,AutoTokenizer
    from peft import PeftModel
    torch.set_num_threads(2);torch.manual_seed(42)
    name,rev,arch=BASES["qwen"];kw=dict(revision=rev,trust_remote_code=False)
    tok=AutoTokenizer.from_pretrained(name,**kw);base=AutoModelForCausalLM.from_pretrained(name,torch_dtype=torch.float32,low_cpu_mem_usage=True,**kw)
    if base.config.model_type!=arch:raise ValueError("architecture")
    for k in ("temperature","top_p","top_k"):setattr(base.generation_config,k,None)
    before=evaluate(base,tok,rows,a.mathlib);after=evaluate(PeftModel.from_pretrained(base,adapter,is_trainable=False),tok,rows,a.mathlib)
    report.update(status="completed",base=name,revision=rev,weight_sha256=WEIGHT_SHA,before=before,after=after)
    out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({**{k:v for k,v in report.items() if k not in ("attempts","before","after")},"before":{k:v for k,v in before.items() if k!="rows"},"after":{k:v for k,v in after.items() if k!="rows"}},ensure_ascii=False),flush=True)
if __name__=="__main__":main()
