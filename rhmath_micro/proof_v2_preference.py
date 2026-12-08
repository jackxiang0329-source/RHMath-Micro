"""从V2实际失败证明构造偏好对；冻结参考模型，离线内核监督，不用开发题训练。"""
import argparse,hashlib,json,random,tempfile,time
from collections import Counter
from pathlib import Path
from .herald_adapt import load,prompt,evaluate
from .herald_verified import prepare,verify,proof_allowed,DATA_SHA
from .herald_audit import FIELDS
from .proof_v2_replay import WEIGHT,reconstruct,compare
from .compare import BASES
from .dpo import logprob,dpo_loss,pair_metrics

def select_train(rows,oldtrain,report,held,cap=4):
    used=set(report["train_ids"])
    if len(used)!=156:raise ValueError("unexpected training count")
    by={r["id"]:r for r in rows+oldtrain if r["id"] in used}
    if set(by)!=used:raise ValueError("missing training goal")
    for k in ("id","statement_sha256","module_group"):
        if {r[k] for r in by.values()}&{r[k] for v in held.values() for r in v}:raise ValueError("protected evaluation overlap "+k)
    counts=Counter();out=[]
    for r in sorted(by.values(),key=lambda r:hashlib.sha256(str(r["id"]).encode()).hexdigest()):
        if r["partition"]!="train":raise ValueError("unexpected partition")
        if counts[r["topic"]]<cap:out.append(r);counts[r["topic"]]+=1
    return out

def is_negative(raw,status,cut,reference):
    # Exclude syntax-only rejects, timeouts, truncation and identical reference.
    return not cut and status=="unverified" and proof_allowed(raw.strip()) and raw.strip()!=reference

def encode(tok,r,chosen,rejected):
    import torch
    pre=tok.encode(prompt(tok,r),add_special_tokens=False);out=[]
    for value in (chosen,rejected):
        target=tok.encode(value,add_special_tokens=False)+[tok.eos_token_id]
        if not pre or not target or len(pre)+len(target)>768:return None
        out.append((torch.tensor([pre+target]),len(pre)))
    return tuple(out)

def main():
    p=argparse.ArgumentParser();p.add_argument("--input",required=True);p.add_argument("--source",required=True);p.add_argument("--adapter",required=True);p.add_argument("--mathlib",required=True);p.add_argument("--out",required=True);a=p.parse_args()
    import pyarrow.parquet as pq
    path=Path(a.input);folder=Path(a.adapter)
    if path.stat().st_size>100_000_000 or hashlib.sha256(path.read_bytes()).hexdigest()!=DATA_SHA:raise ValueError("source digest")
    if hashlib.sha256((folder/"adapter/adapter_model.safetensors").read_bytes()).hexdigest()!=WEIGHT:raise ValueError("weight digest")
    historical=json.loads((folder/"metrics.json").read_text(encoding="utf-8"))
    oldtrain,olddev=load(a.source);f=pq.ParquetFile(path)
    rows=[r for b in f.iter_batches(batch_size=128,columns=FIELDS) for raw in b.to_pylist() if (r:=prepare(raw))]
    held=reconstruct(rows,oldtrain,olddev,historical);train=select_train(rows,oldtrain,historical,held)
    import torch
    from transformers import AutoModelForCausalLM,AutoTokenizer
    from peft import PeftModel
    torch.manual_seed(42);torch.set_num_threads(2)
    name,rev,arch=BASES["qwen"];kw=dict(revision=rev,trust_remote_code=False)
    tok=AutoTokenizer.from_pretrained(name,**kw);base=AutoModelForCausalLM.from_pretrained(name,torch_dtype=torch.float32,low_cpu_mem_usage=True,**kw)
    if base.config.model_type!=arch:raise ValueError("architecture")
    for k in ("temperature","top_p","top_k"):setattr(base.generation_config,k,None)
    model=PeftModel.from_pretrained(base,folder/"adapter",is_trainable=True)
    mined=evaluate(model,tok,train,a.mathlib)
    if [r["id"] for r in train]!=[r["id"] for r in mined["rows"]]:raise ValueError("mining order")
    pairs=[];records=[]
    with tempfile.TemporaryDirectory() as d:
        file=Path(d)/"Goal.lean"
        for r,g in zip(train,mined["rows"]):
            raw=g["response"].strip()
            if not is_negative(raw,g["status"],g["truncated"],r["proof"]):continue
            positive=verify(r,r["proof"],a.mathlib,file);negative=verify(r,raw,a.mathlib,file)
            if positive["status"]!="verified" or negative["status"]!="unverified":continue
            encoded=encode(tok,r,r["proof"],raw)
            if encoded is None:continue
            pairs.append(encoded)
            records.append(dict(id=r["id"],topic=r["topic"],chosen=r["proof"],rejected=raw,chosen_check=positive,rejected_check=negative))
    out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    report=dict(parent_weight_sha256=WEIGHT,mined=len(train),mining_status_counts=mined["status_counts"],accepted_pairs=len(pairs),topics=dict(Counter(r["topic"] for r in records)),scope="own V2 failed short proof versus verified reference, training IDs only; invalid kernel proof is not proof of a false theorem; no natural proof certification")
    (out/"pairs.json").write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding="utf-8")
    (out/"admission.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(report,ensure_ascii=False),flush=True)
    if len(pairs)<8 or len(report["topics"])<4:
        report["status"]="insufficient_pairs";(out/"metrics.json").write_text(json.dumps(report,ensure_ascii=False));return
    before={k:evaluate(model,tok,v,a.mathlib) for k,v in held.items()}
    # Reference is the *same frozen V2* before updates. No second model in RAM.
    model.eval()
    with torch.no_grad():refs=[(float(logprob(model,c)),float(logprob(model,r))) for c,r in pairs]
    initial=pair_metrics(model,pairs,refs)
    params=[v for v in model.parameters() if v.requires_grad];opt=torch.optim.AdamW(params,lr=1e-5)
    order=list(range(len(pairs)));random.Random(42).shuffle(order)
    losses=[];start=time.monotonic()
    for i in order:
        c,r=pairs[i];rc,rr=refs[i];beta=0.1
        with torch.no_grad():
            pc=logprob(model,c);pr=logprob(model,r);m=(pc-pr)-(rc-rr)
            value=dpo_loss(pc,pr,rc,rr,beta);slope=-beta*torch.sigmoid(-beta*m)
        opt.zero_grad(set_to_none=True)
        (slope*logprob(model,c)).backward();(-slope*logprob(model,r)).backward()
        if not torch.isfinite(value) or any(v.grad is not None and not torch.isfinite(v.grad).all() for v in params):raise RuntimeError("nonfinite preference update")
        torch.nn.utils.clip_grad_norm_(params,1.0);opt.step();losses.append(float(value))
    seconds=time.monotonic()-start;final=pair_metrics(model,pairs,refs)
    after={k:evaluate(model,tok,v,a.mathlib) for k,v in held.items()}
    changes={k:compare(before[k],v) for k,v in after.items()}
    model.save_pretrained(out/"adapter",safe_serialization=True)
    report.update(status="completed",base=name,revision=rev,steps=len(losses),training_seconds=seconds,losses=losses,weight_sha256=hashlib.sha256((out/"adapter/adapter_model.safetensors").read_bytes()).hexdigest(),train_pair_margin_before=initial,train_pair_margin_after=final,before=before,after=after,changes=changes)
    try:
        import resource
        report["peak_rss_kib_linux"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    except ImportError:report["peak_rss_kib_linux"]=None
    (out/"metrics.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({**{k:v for k,v in report.items() if k not in ("losses","before","after","train_pair_margin_before","train_pair_margin_after")},"before":{k:{x:y for x,y in v.items() if x!="rows"} for k,v in before.items()},"after":{k:{x:y for x,y in v.items() if x!="rows"} for k,v in after.items()}},ensure_ascii=False),flush=True)
if __name__=="__main__":main()
