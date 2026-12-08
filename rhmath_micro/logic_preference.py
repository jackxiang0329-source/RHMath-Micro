"""正确与错误数学证明的DPO+正确答案监督锚；固定参考分数，不加载第二份模型。"""
import argparse,hashlib,json,math,time,random
from pathlib import Path
from dataclasses import asdict
from .logic_preference_data import dataset
from .reasoning_repair import Experiment,BASES,prompt,write,summarise,peak_memory,MAX_CONTEXT,MAX_NEW
from .training_gain import assess_gain
from .dpo import logprob,dpo_loss

BETA=.1
ANCHOR=.1
LR=1e-5

def encode(tok,rows):
    import torch
    out=[]
    for r in rows:
        pre=tok.encode(prompt(tok,r["case"]["question"]),add_special_tokens=False)
        arms=[]
        for key in ("chosen","rejected"):
            target=tok.encode(r[key],add_special_tokens=False)+[tok.eos_token_id]
            if not pre or not target or len(pre)+len(target)>MAX_CONTEXT:raise ValueError("complete preference context")
            arms.append((torch.tensor([pre+target]),len(pre)))
        out.append(tuple(arms))
    return out

def reference(exp,model,encoded):
    import torch
    model.eval();out=[]
    with torch.no_grad():
        for c,r in encoded:
            exp.check()
            values=(float(logprob(model,c)),float(logprob(model,r)))
            if not all(math.isfinite(v) for v in values):raise RuntimeError("nonfinite reference")
            out.append(values)
    return out

def stats(rows,refs,values):
    if not len(rows)==len(refs)==len(values) or not rows:raise ValueError("pair count")
    out=[]
    for r,(rc,rr),(c,b) in zip(rows,refs,values):
        out.append(dict(key=r["key"],kind=r["kind"],domain=r["case"]["level"],chosen=c,rejected=b,
            margin=c-b,relative=(c-b)-(rc-rr),chosen_delta=c-rc,rejected_delta=b-rr))
    def aggregate(rs):
        n=len(rs)
        return dict(n=n,preferred=sum(r["margin"]>0 for r in rs),
            mean_margin=sum(r["margin"] for r in rs)/n,mean_relative=sum(r["relative"] for r in rs)/n,
            mean_chosen_delta=sum(r["chosen_delta"] for r in rs)/n)
    return dict(**aggregate(out),by_kind={k:aggregate([r for r in out if r["kind"]==k]) for k in sorted({r["kind"] for r in out})},rows=out)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True);p.add_argument("--audit-only",action="store_true")
    p.add_argument("--allow-download",action="store_true")
    p.add_argument("--course",choices=("original","proof-condition"),default="original");a=p.parse_args()
    if a.course=="proof-condition":
        from .proof_condition_data import dataset as proof_dataset
        train,dev,held=proof_dataset()
    else:
        train,dev,held=dataset()
    out=a.out;out.mkdir(parents=True,exist_ok=False)
    hashes={k:write(out/(k+".json"),v) for k,v in (("train",train),("preference_dev",dev),("free_dev",[asdict(c) for c in held]))}
    config=dict(course=a.course,base=BASES["math"],seed=42,threads=2,dtype="bfloat16",context=MAX_CONTEXT,max_new=MAX_NEW,
        beta=BETA,anchor=ANCHOR,lr=LR,steps=len(train),data_sha256=hashes,free_keys=[c.key for c in held])
    report=dict(status="audited",promotion="not_approved",counts=dict(train=len(train),preference_dev=len(dev),free_dev=len(held)),
        scope="authored contrast; public development preferences and free scalar answers, not proof certification")
    write(out/"manifest.json",config);write(out/"metrics.json",report);print(json.dumps(report),flush=True)
    if a.audit_only:return
    import torch
    from peft import LoraConfig,get_peft_model
    torch.manual_seed(42);torch.set_num_threads(2)
    exp=Experiment(out,30,a.allow_download);base,tok,_=exp.load("math")
    x=encode(tok,train);y=encode(tok,dev)
    model=get_peft_model(base,LoraConfig(task_type="CAUSAL_LM",r=8,lora_alpha=16,lora_dropout=0,target_modules=["q_proj","v_proj"]))
    ref_start=time.monotonic()
    rt=reference(exp,model,x);rd=reference(exp,model,y)
    ref_seconds=time.monotonic()-ref_start
    write(out/"reference.json",dict(train=rt,dev=rd))
    before=exp.evaluate(model,tok,held,"before");initial=stats(dev,rd,rd)
    report.update(status="baseline_only",before=summarise(before),preference_before=initial,reference_seconds=ref_seconds)
    write(out/"metrics.json",report)
    params=[v for v in model.parameters() if v.requires_grad]
    opt=torch.optim.AdamW(params,lr=LR);model.eval()
    reserve=max(90,1.25*sum(r["seconds"] for r in before)+ref_seconds+30)
    order=list(range(len(train)));random.Random(42).shuffle(order)
    write(out/"schedule.json",[train[i]["key"] for i in order])
    logs=[];start=time.monotonic()
    def stage():
        dst=out/("stage-%04d"%len(logs));tmp=out/(".stage-%04d.tmp"%len(logs));tmp.mkdir()
        model.save_pretrained(tmp/"adapter",safe_serialization=True)
        h=hashlib.sha256((tmp/"adapter/adapter_model.safetensors").read_bytes()).hexdigest()
        meta=dict(status="trained_not_evaluated",steps=len(logs),chosen_tokens=sum(r["chosen_tokens"] for r in logs),
            rejected_tokens=sum(r["rejected_tokens"] for r in logs),weight_sha256=h)
        write(tmp/"metrics.json",meta);write(tmp/"steps.json",logs);tmp.rename(dst)
        report.update(**meta,latest_stage=dst.name,training_seconds=time.monotonic()-start);write(out/"metrics.json",report)
    for i in order:
        exp.check()
        if exp.deadline-time.monotonic()<reserve:break
        c,r=x[i];rc,rr=rt[i];nc=c[0].shape[1]-c[1];nr=r[0].shape[1]-r[1]
        with torch.no_grad():
            pc=logprob(model,c);pr=logprob(model,r)
            loss=dpo_loss(pc,pr,rc,rr,BETA)-ANCHOR*pc/nc
            slope=-BETA*torch.sigmoid(-BETA*((pc-pr)-(rc-rr)))
        if not torch.isfinite(loss):raise RuntimeError("nonfinite preference objective")
        opt.zero_grad(set_to_none=True)
        # 顺序回传精确梯度，减少同时保存两份计算图的内存开销。
        ((slope-ANCHOR/nc)*logprob(model,c)).backward()
        (-slope*logprob(model,r)).backward()
        torch.nn.utils.clip_grad_norm_(params,1,error_if_nonfinite=True);opt.step()
        logs.append(dict(key=train[i]["key"],kind=train[i]["kind"],chosen_tokens=nc,rejected_tokens=nr,loss=float(loss)))
        write(out/"steps.json",logs)
        exp.check()
        if len(logs)%4==0:stage()
        print(json.dumps(dict(phase="update",step=len(logs),**logs[-1])),flush=True)
    if not logs:raise RuntimeError("no updates")
    if report.get("steps")!=len(logs):stage()
    final=stats(dev,rd,reference(exp,model,y))
    after=exp.evaluate(model,tok,held,"after")
    gate=assess_gain(before,after,config["free_keys"])
    lost=[r["key"] for r,s in zip(before,after) if r["answer_correct"] and not s["answer_correct"]]
    if lost:gate["decision"]="reject_regression";gate["reasons"].append("answer_only_correctness_lost")
    report.update(status="evaluated_development" if len(logs)==len(train) else "partial_updates_evaluated",gate=gate,
        answer_only_lost=lost,after=summarise(after),preference_after=final,peak_rss_kib_linux=peak_memory())
    write(out/"metrics.json",report)
    print(json.dumps({**report,"preference_before":{k:v for k,v in initial.items() if k!="rows"},
        "preference_after":{k:v for k,v in final.items() if k!="rows"}},ensure_ascii=False),flush=True)
    if len(logs)!=len(train):raise SystemExit(2)

if __name__=="__main__":main()
