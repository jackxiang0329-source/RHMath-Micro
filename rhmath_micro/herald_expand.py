"""扩大真实内核准入训练，冻结旧开发及迁移分组，继续训练已有权重。"""
import argparse,hashlib,json,random,tempfile,time
from pathlib import Path
from collections import Counter
from .herald_verified import prepare,verify,DATA_SHA
from .herald_audit import FIELDS
from .herald_adapt import load,prompt,evaluate
from .herald_transfer import WEIGHT_SHA
from .compare import BASES

TRANSFER_IDS={3838,4607,13003,13835,19387,21093,26385,26683,29526,33309,41482}
def partition_rows(rows,old,transfer_ids=TRANSFER_IDS,train_cap=24,dev_cap=3):
    seen={r["statement_sha256"] for r in old}
    oldgroups={r["module_group"] for r in old}
    ids={r["id"] for r in old}
    transfer=[r for r in rows if r["id"] in transfer_ids]
    if {r["id"] for r in transfer}!=transfer_ids:raise ValueError("missing frozen transfer records")
    protected=oldgroups|{r["module_group"] for r in transfer}
    seen|={r["statement_sha256"] for r in transfer}
    counts=Counter();result=[]
    for r in sorted(rows,key=lambda x:hashlib.sha256(str(x["id"]).encode()).hexdigest()):
        if r["id"] in ids or r["id"] in transfer_ids or r["statement_sha256"] in seen or r["module_group"] in protected:continue
        p=r["partition"];k=(p,r["topic"])
        if counts[k]>=(train_cap if p=="train" else dev_cap):continue
        counts[k]+=1;seen.add(r["statement_sha256"]);result.append(r)
    return result,transfer

def main():
    p=argparse.ArgumentParser();p.add_argument("--input",required=True);p.add_argument("--source",required=True);p.add_argument("--adapter",required=True);p.add_argument("--mathlib",required=True);p.add_argument("--out",required=True);a=p.parse_args()
    import pyarrow.parquet as pq
    path=Path(a.input)
    if path.stat().st_size>100_000_000 or hashlib.sha256(path.read_bytes()).hexdigest()!=DATA_SHA:raise ValueError("data digest")
    oldtrain,olddev=load(a.source);adapter=Path(a.adapter)/"adapter"
    if hashlib.sha256((adapter/"adapter_model.safetensors").read_bytes()).hexdigest()!=WEIGHT_SHA:raise ValueError("weight digest")
    f=pq.ParquetFile(path);rows=[r for b in f.iter_batches(batch_size=128,columns=FIELDS) for raw in b.to_pylist() if (r:=prepare(raw))]
    candidates,transfer=partition_rows(rows,oldtrain+olddev)
    out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    accepted={"train":[],"dev":[]};attempts=[]
    with tempfile.TemporaryDirectory() as d:
        for r in candidates:
            v=verify(r,r["proof"],a.mathlib,Path(d)/"Goal.lean")
            attempts.append(dict(id=r["id"],topic=r["topic"],partition=r["partition"],status=v["status"]))
            if v["status"]=="verified":accepted[r["partition"]].append(dict(r,kernel_check=v))
    report=dict(new_candidates=len(candidates),new_verified={k:len(v) for k,v in accepted.items()},topics={k:dict(Counter(r["topic"] for r in v)) for k,v in accepted.items()},attempts=attempts,old_transfer_ids=sorted(TRANSFER_IDS))
    (out/"admission.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k!="attempts"},ensure_ascii=False),flush=True)
    if len(accepted["train"])<32 or len(report["topics"]["train"])<4 or len(accepted["dev"])<5:
        report["status"]="insufficient_new_verified";(out/"metrics.json").write_text(json.dumps(report,indent=2));return
    train=oldtrain+accepted["train"];dev=accepted["dev"]
    test=olddev+transfer+dev
    for k in ("id","statement_sha256","module_group"):
        if {r[k] for r in train}&{r[k] for r in test}:raise RuntimeError("overlap "+k)
    import torch
    from transformers import AutoModelForCausalLM,AutoTokenizer
    from peft import PeftModel
    torch.manual_seed(42);torch.set_num_threads(2)
    name,rev,arch=BASES["qwen"];kw=dict(revision=rev,trust_remote_code=False)
    tok=AutoTokenizer.from_pretrained(name,**kw);base=AutoModelForCausalLM.from_pretrained(name,torch_dtype=torch.float32,low_cpu_mem_usage=True,**kw)
    if base.config.model_type!=arch:raise ValueError("architecture")
    for k in ("temperature","top_p","top_k"):setattr(base.generation_config,k,None)
    model=PeftModel.from_pretrained(base,adapter,is_trainable=True)
    sets={"old_dev":olddev,"old_transfer":transfer,"new_dev":dev}
    before={k:evaluate(model,tok,v,a.mathlib) for k,v in sets.items()}
    fit=[]
    for r in train:
        prefix=tok.encode(prompt(tok,r),add_special_tokens=False);target=tok.encode(r["proof"],add_special_tokens=False)+[tok.eos_token_id]
        if len(prefix)+len(target)<=768:fit.append((r,prefix,target))
    if sum(r["id"] not in {v["id"] for v in oldtrain} for r,_,_ in fit)<32:raise RuntimeError("new context gate")
    random.Random(42).shuffle(fit);model.train();params=[p for p in model.parameters() if p.requires_grad];opt=torch.optim.AdamW(params,lr=5e-5)
    losses=[];start=time.monotonic()
    for i,(_,prefix,target) in enumerate(fit):
        ids=torch.tensor([prefix+target]);labels=torch.tensor([[-100]*len(prefix)+target])
        opt.zero_grad(set_to_none=True);loss=model(input_ids=ids,labels=labels,use_cache=False).loss
        if not torch.isfinite(loss):raise RuntimeError("nonfinite")
        loss.backward();torch.nn.utils.clip_grad_norm_(params,1.0);opt.step();losses.append(float(loss.detach()))
        if (i+1)%32==0:print(json.dumps(dict(step=i+1,loss=losses[-1])),flush=True)
    seconds=time.monotonic()-start;after={k:evaluate(model,tok,v,a.mathlib) for k,v in sets.items()}
    model.save_pretrained(out/"adapter",safe_serialization=True)
    weight=out/"adapter/adapter_model.safetensors"
    report.update(status="completed",base=name,revision=rev,fit_train=len(fit),train_ids=[r["id"] for r,_,_ in fit],steps=len(losses),training_seconds=seconds,losses=losses,weight_sha256=hashlib.sha256(weight.read_bytes()).hexdigest(),parent_weight_sha256=WEIGHT_SHA,before=before,after=after,scope="pure model restricted formal tactic; prior adapter vs continued adapter; shared individual modules and public pretraining contamination possible")
    try:
        import resource
        report["peak_rss_kib_linux"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    except ImportError:report["peak_rss_kib_linux"]=None
    (out/"metrics.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({**{k:v for k,v in report.items() if k not in ("attempts","losses","before","after","train_ids")},"before":{k:{a:b for a,b in v.items() if a!="rows"} for k,v in before.items()},"after":{k:{a:b for a,b in v.items() if a!="rows"} for k,v in after.items()}},ensure_ascii=False),flush=True)
if __name__=="__main__":main()
