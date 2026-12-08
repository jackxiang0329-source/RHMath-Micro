"""Proof-V2独立权重重载及精度对照；严格重建冻结评测集。"""
import argparse,hashlib,json,time
from pathlib import Path
from .herald_adapt import load,evaluate
from .herald_expand import partition_rows
from .herald_verified import prepare,DATA_SHA
from .herald_audit import FIELDS
from .compare import BASES
WEIGHT="613bf029d8a5b8d103c5465bac13bb3302b025da63f7d4d3c35623fad2976e13"
EXPECTED={"old_dev":(19,7),"old_transfer":(11,3),"new_dev":(7,3)}
def reconstruct(rows,oldtrain,olddev,report):
    candidates,transfer=partition_rows(rows,oldtrain+olddev)
    if report.get("weight_sha256")!=WEIGHT or report.get("status")!="completed" or report.get("new_verified")!={"train":113,"dev":7}:raise ValueError("unexpected training record")
    if [(r["id"],r["partition"]) for r in candidates]!=[(r["id"],r["partition"]) for r in report["attempts"]]:raise ValueError("candidate identity/order mismatch")
    passed={r["id"] for r in report["attempts"] if r["partition"]=="dev" and r["status"]=="verified"}
    sets={"old_dev":olddev,"old_transfer":transfer,"new_dev":[r for r in candidates if r["id"] in passed]}
    used=set(report["train_ids"])
    possible={r["id"] for r in oldtrain}|{r["id"] for r in report["attempts"] if r["partition"]=="train" and r["status"]=="verified"}
    if len(used)!=156 or not used<=possible:raise ValueError("unexpected training identity")
    for k,v in sets.items():
        old=report["after"][k]
        if (len(v),old["verified"])!=EXPECTED[k] or [r["id"] for r in v]!=[r["id"] for r in old["rows"]] or used&{r["id"] for r in v}:raise ValueError("evaluation identity mismatch "+k)
    return sets
def compare(old,new):
    if [r["id"] for r in old["rows"]]!=[r["id"] for r in new["rows"]]:raise ValueError("different evaluation order")
    return dict(response_matches=sum(a["response"]==b["response"] for a,b in zip(old["rows"],new["rows"])),status_matches=sum(a["status"]==b["status"] for a,b in zip(old["rows"],new["rows"])),new_success=sum(a["status"]!="verified" and b["status"]=="verified" for a,b in zip(old["rows"],new["rows"])),lost_success=sum(a["status"]=="verified" and b["status"]!="verified" for a,b in zip(old["rows"],new["rows"])))
def main():
    p=argparse.ArgumentParser();p.add_argument("--input",required=True);p.add_argument("--source",required=True);p.add_argument("--adapter",required=True);p.add_argument("--mathlib",required=True);p.add_argument("--dtype",choices=("float32","bfloat16"),required=True);p.add_argument("--out",required=True);a=p.parse_args()
    import pyarrow.parquet as pq
    path=Path(a.input)
    if path.stat().st_size>100_000_000 or hashlib.sha256(path.read_bytes()).hexdigest()!=DATA_SHA:raise ValueError("source checksum")
    folder=Path(a.adapter);weight=folder/"adapter/adapter_model.safetensors"
    if hashlib.sha256(weight.read_bytes()).hexdigest()!=WEIGHT:raise ValueError("adapter checksum")
    report=json.loads((folder/"metrics.json").read_text(encoding="utf-8"))
    train,dev=load(a.source);f=pq.ParquetFile(path)
    rows=[r for b in f.iter_batches(batch_size=128,columns=FIELDS) for raw in b.to_pylist() if (r:=prepare(raw))]
    sets=reconstruct(rows,train,dev,report)
    import torch
    from transformers import AutoModelForCausalLM,AutoTokenizer
    from peft import PeftModel
    torch.manual_seed(42);torch.set_num_threads(2)
    name,rev,arch=BASES["qwen"];kw=dict(revision=rev,trust_remote_code=False)
    t=time.monotonic();tok=AutoTokenizer.from_pretrained(name,**kw)
    base=AutoModelForCausalLM.from_pretrained(name,torch_dtype=getattr(torch,a.dtype),low_cpu_mem_usage=True,**kw)
    if base.config.model_type!=arch:raise ValueError("architecture")
    for k in ("temperature","top_p","top_k"):setattr(base.generation_config,k,None)
    model=PeftModel.from_pretrained(base,folder/"adapter",is_trainable=False)
    load_seconds=time.monotonic()-t
    result={k:evaluate(model,tok,v,a.mathlib) for k,v in sets.items()}
    changes={k:compare(report["after"][k],v) for k,v in result.items()}
    output=dict(base=name,revision=rev,dtype=a.dtype,weight_sha256=WEIGHT,load_seconds=load_seconds,results=result,comparison_to_training_log=changes,scope=f"fresh process replay of 37 frozen public formal goals; not new blind test; {a.dtype} base and PEFT default adapter dtype")
    try:
        import resource
        output["peak_rss_kib_linux"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    except ImportError:output["peak_rss_kib_linux"]=None
    out=Path(a.out);out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(output,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({**{k:v for k,v in output.items() if k!="results"},"results":{k:{x:y for x,y in v.items() if x!="rows"} for k,v in result.items()}},ensure_ascii=False),flush=True)
    if a.dtype=="float32" and any(v["response_matches"]!=EXPECTED[k][0] or v["status_matches"]!=EXPECTED[k][0] for k,v in changes.items()):raise RuntimeError("FP32 replay differs; see recorded comparison")
if __name__=="__main__":main()
