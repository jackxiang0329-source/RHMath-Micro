"""冻结V2与DPO权重的新模块迁移对照；排除历次候选，不重训、不调参。"""
import argparse,hashlib,json,tempfile,time
from pathlib import Path
from collections import Counter
from .herald_audit import FIELDS
from .herald_verified import DATA_SHA,prepare,verify
from .herald_multistep import prepare_multi
from .herald_adapt import load,evaluate
from .herald_transfer import select as first_transfer
from .proof_v2_replay import WEIGHT,reconstruct,compare
from .compare import BASES
DPO_WEIGHT="40d92e48eceaea354f8f9a4fd48fa9fb1eed8897ff228f0fc8a873562df5f599"
MULTI_WEIGHT="70b9d69711f8d7620fd32a6e655f3a83ba806e089d007059a17c87148bcd2e97"

def select(rows,protected,cap=4):
    ids={r["id"] for r in protected};stmts={r["statement_sha256"] for r in protected};groups={r["module_group"] for r in protected}
    selected=[];counts=Counter()
    for r in sorted(rows,key=lambda x:hashlib.sha256(("pref-transfer-v1:"+str(x["id"])).encode()).hexdigest()):
        if r["partition"]!="dev" or r["id"] in ids or r["statement_sha256"] in stmts or r["module_group"] in groups or counts[r["topic"]]>=cap:continue
        selected.append(r);ids.add(r["id"]);stmts.add(r["statement_sha256"]);groups.add(r["module_group"]);counts[r["topic"]]+=1
    return selected

def read_report(folder,name="metrics.json"):
    p=Path(folder)/name
    if p.stat().st_size>5_000_000:raise ValueError("artifact budget")
    return json.loads(p.read_text(encoding="utf-8"))
def weight(folder,expected):
    p=Path(folder)/"adapter/adapter_model.safetensors"
    if p.stat().st_size>50_000_000 or hashlib.sha256(p.read_bytes()).hexdigest()!=expected:raise ValueError("weight checksum")
    return p.parent

def main():
    p=argparse.ArgumentParser();p.add_argument("--input",required=True);p.add_argument("--source",required=True);p.add_argument("--adapter",required=True);p.add_argument("--preference",required=True);p.add_argument("--multi",required=True);p.add_argument("--mathlib",required=True);p.add_argument("--out",required=True);a=p.parse_args()
    import pyarrow.parquet as pq
    path=Path(a.input)
    if path.stat().st_size>100_000_000 or hashlib.sha256(path.read_bytes()).hexdigest()!=DATA_SHA:raise ValueError("data digest")
    parent=weight(a.adapter,WEIGHT);candidate=weight(a.preference,DPO_WEIGHT)
    hist=read_report(a.adapter);dpo=read_report(a.preference);multi=read_report(a.multi)
    if dpo.get("weight_sha256")!=DPO_WEIGHT or dpo.get("parent_weight_sha256")!=WEIGHT or dpo.get("status")!="completed" or dpo.get("steps")!=16:raise ValueError("DPO provenance")
    if multi.get("weight_sha256")!=MULTI_WEIGHT or multi.get("status")!="completed":raise ValueError("multi provenance")
    oldtrain,olddev=load(a.source);f=pq.ParquetFile(path);raw=[];single=[];multip=[]
    for b in f.iter_batches(batch_size=128,columns=FIELDS):
        for row in b.to_pylist():
            raw.append(row)
            r=prepare(row)
            if r:single.append(r)
            r=prepare_multi(row)
            if r:multip.append(r)
    held=reconstruct(single,oldtrain,olddev,hist)
    prior_transfer=first_transfer(iter(raw),oldtrain+olddev)
    del raw
    # Include every first verification, original transfer candidate, V2 attempt,
    # and multi-step attempt, not only successful training rows.
    first=read_report(a.source,"admission.json")
    pairs=read_report(a.preference,"pairs.json")
    if len(pairs)!=16 or not {r["id"] for r in pairs}<=set(hist["train_ids"]):raise ValueError("preference train leakage")
    ids={r["id"] for r in first["attempts"]+hist["attempts"]+multi["attempts"]+prior_transfer+oldtrain+olddev}
    ids|={r["id"] for v in held.values() for r in v}
    protected=[r for r in single+multip if r["id"] in ids]
    if {r["id"] for r in protected}!=ids:raise ValueError("prior candidate reconstruction")
    selected=select(single,protected);verified=[];attempts=[];counts=Counter()
    with tempfile.TemporaryDirectory() as d:
        for r in selected:
            if counts[r["topic"]]>=2:continue
            check=verify(r,r["proof"],a.mathlib,Path(d)/"Goal.lean")
            attempts.append(dict(id=r["id"],topic=r["topic"],status=check["status"]))
            if check["status"]=="verified":verified.append(r);counts[r["topic"]]+=1
    report=dict(protected_ids=len(ids),protected_groups=len({r["module_group"] for r in protected}),candidates=len(selected),selected=len(verified),topics=dict(counts),attempts=attempts,ids=[r["id"] for r in verified],scope="unseen complete import combinations and exact statement IDs relative to registered prior Herald candidates; public dataset, shared individual modules possible; no secret blind test; no retraining")
    out=Path(a.out);out.parent.mkdir(parents=True,exist_ok=True)
    print(json.dumps(report,ensure_ascii=False),flush=True)
    if len(verified)<6 or len(counts)<4:
        report["status"]="insufficient_new_goals";out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8");return
    import torch
    from transformers import AutoTokenizer,AutoModelForCausalLM
    from peft import PeftModel
    torch.set_num_threads(2);torch.manual_seed(42)
    name,rev,arch=BASES["qwen"];kw=dict(revision=rev,trust_remote_code=False)
    tok=AutoTokenizer.from_pretrained(name,**kw);base=AutoModelForCausalLM.from_pretrained(name,torch_dtype=torch.float32,low_cpu_mem_usage=True,**kw)
    if base.config.model_type!=arch:raise ValueError("architecture")
    for k in ("temperature","top_p","top_k"):setattr(base.generation_config,k,None)
    model=PeftModel.from_pretrained(base,parent,adapter_name="v2",is_trainable=False)
    model.load_adapter(candidate,adapter_name="dpo",is_trainable=False)
    result={}
    for label in ("v2","dpo"):
        model.set_adapter(label)
        result[label]=evaluate(model,tok,verified,a.mathlib)
    report.update(status="completed",base=name,revision=rev,parent_weight_sha256=WEIGHT,dpo_weight_sha256=DPO_WEIGHT,results=result,comparison=compare(result["v2"],result["dpo"]))
    try:
        import resource
        report["peak_rss_kib_linux"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    except ImportError:report["peak_rss_kib_linux"]=None
    out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({**{k:v for k,v in report.items() if k not in ("attempts","results")},"results":{k:{x:y for x,y in v.items() if x!="rows"} for k,v in result.items()}},ensure_ascii=False),flush=True)
if __name__=="__main__":main()
