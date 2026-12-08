"""简洁数学证明蒸馏对照：相同题目、更新数、推理预算，监督token据实报告。"""
import argparse,hashlib,json,time
from pathlib import Path
from dataclasses import asdict
from .short_reasoning_data import dataset
from .reasoning_repair import Experiment,prompt,write,peak_memory,BASES,MAX_CONTEXT,MAX_NEW,summarise
from .training_gain import assess_gain

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--arm",choices=("full","concise"),required=True);p.add_argument("--out",type=Path,required=True)
    p.add_argument("--allow-download",action="store_true");a=p.parse_args()
    import torch
    from peft import get_peft_model,LoraConfig
    torch.manual_seed(42);torch.set_num_threads(2)
    train,dev,transfer=dataset();held=dev+transfer
    out=a.out;out.mkdir(parents=True,exist_ok=False)
    hashes=dict(train=write(out/"train.json",[dict(case=asdict(r["case"]),compact=r["compact"]) for r in train]),
                dev=write(out/"dev.json",[asdict(c) for c in dev]),transfer=write(out/"transfer.json",[asdict(c) for c in transfer]))
    exp=Experiment(out,30,a.allow_download);base,tok,_=exp.load("math")
    fits={style:[] for style in ("full","concise")}
    for item in train:
        c=item["case"];pre=tok.encode(prompt(tok,c.question),add_special_tokens=False)
        for style,proof in (("full",c.proof),("concise",item["compact"])):
            target=tok.encode(" "+c.answer+"\n"+proof,add_special_tokens=False)+[tok.eos_token_id]
            if not pre or not target or len(pre)+len(target)>MAX_CONTEXT:raise ValueError("full target context")
            fits[style].append((c,pre,target))
    counts={k:sum(len(t) for _,_,t in rows) for k,rows in fits.items()}
    # 仅报告实际token差异，若未缩短则不运行无意义的消融。
    if counts["concise"]>=counts["full"]:raise ValueError("compact targets did not reduce total tokens")
    config=dict(arm=a.arm,base=BASES["math"],data_sha256=hashes,seed=42,dtype="bfloat16",threads=2,lr=2e-5,
        steps=len(train),max_new=MAX_NEW,context=MAX_CONTEXT,planned_tokens=counts,keys=[c.key for c in held])
    write(out/"manifest.json",config)
    model=get_peft_model(base,LoraConfig(task_type="CAUSAL_LM",r=8,lora_alpha=16,lora_dropout=0,target_modules=["q_proj","v_proj"]))
    before=exp.evaluate(model,tok,held,"before")
    report=dict(status="baseline_only",arm=a.arm,steps=0,planned_tokens=counts,promotion="not_approved")
    write(out/"metrics.json",report)
    params=[v for v in model.parameters() if v.requires_grad];opt=torch.optim.AdamW(params,lr=2e-5)
    reserve=max(60,1.3*sum(r["seconds"] for r in before)+30);logs=[];start=time.monotonic();model.train()
    def stage():
        dst=out/("stage-%04d"%len(logs));tmp=out/(".stage-%04d.tmp"%len(logs));tmp.mkdir()
        model.save_pretrained(tmp/"adapter",safe_serialization=True)
        h=hashlib.sha256((tmp/"adapter/adapter_model.safetensors").read_bytes()).hexdigest()
        meta=dict(status="trained_not_evaluated",steps=len(logs),target_tokens=sum(r["tokens"] for r in logs),weight_sha256=h)
        write(tmp/"metrics.json",meta);write(tmp/"steps.json",logs);tmp.rename(dst)
        report.update(**meta,latest_stage=dst.name,training_seconds=time.monotonic()-start);write(out/"metrics.json",report)
    for c,pre,target in fits[a.arm]:
        exp.check()
        if exp.deadline-time.monotonic()<reserve:break
        ids=torch.tensor([pre+target]);labels=torch.tensor([[-100]*len(pre)+target])
        opt.zero_grad(set_to_none=True);loss=model(input_ids=ids,labels=labels,use_cache=False).loss
        if not torch.isfinite(loss):raise RuntimeError("nonfinite loss")
        loss.backward();torch.nn.utils.clip_grad_norm_(params,1,error_if_nonfinite=True);opt.step()
        logs.append(dict(key=c.key,tokens=len(target),loss=float(loss.detach())))
        write(out/"steps.json",logs);exp.check()
        if len(logs)%4==0:stage()
    if not logs:raise RuntimeError("no updates")
    if report["steps"]!=len(logs):stage()
    after=exp.evaluate(model,tok,held,"after")
    report.update(status="evaluated_development" if len(logs)==len(train) else "partial_updates_evaluated",
        gate=assess_gain(before,after,config["keys"]),before=summarise(before),after=summarise(after),
        peak_rss_kib_linux=peak_memory(),scope="numeric answer and EOS, not proof certification; no automatic promotion")
    write(out/"metrics.json",report);print(json.dumps(report),flush=True)
    if len(logs)!=len(train):raise SystemExit(2)
if __name__=="__main__":main()
