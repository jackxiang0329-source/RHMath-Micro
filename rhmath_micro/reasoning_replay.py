"""同底座、固定预算的纯模型纠错/回放试验，不自动晋级。"""
import argparse,json,time,hashlib
from dataclasses import asdict
from pathlib import Path
from .reasoning_repair import Experiment,write,peak_memory,prompt,MAX_CONTEXT,MAX_NEW,BASES
from .reasoning_replay_data import curriculum,schedule
from .training_gain import assess_gain

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--arm",choices=("target_only","replay"),required=True)
    p.add_argument("--out",required=True,type=Path)
    p.add_argument("--allow-download",action="store_true")
    p.add_argument("--minutes",type=int,choices=(25,35,40),default=40)
    a=p.parse_args()
    import torch
    from peft import LoraConfig,get_peft_model
    torch.set_num_threads(2);torch.manual_seed(42)
    out=a.out;out.mkdir(parents=True,exist_ok=False)
    groups=curriculum();heldout=groups["target_dev"]+groups["retention"]+groups["new_family"]
    planned=schedule(groups,a.arm)
    hashes={name:write(out/f"data-{name}.json",[asdict(c) for c in rows]) for name,rows in groups.items()}
    config=dict(arm=a.arm,base=BASES["math"],seed=42,dtype="bfloat16",threads=2,lr=2e-5,
                context=MAX_CONTEXT,max_new=MAX_NEW,steps=len(planned),data_sha256=hashes,
                schedule=[c.key for c in planned],evaluation_keys=[c.key for c in heldout],
                scope="same-family dev, historical retention and newly authored family dev; not blind or proof certification")
    write(out/"manifest.json",config)
    exp=Experiment(out,a.minutes,a.allow_download)
    base,tok,load=exp.load("math")
    model=get_peft_model(base,LoraConfig(task_type="CAUSAL_LM",r=8,lora_alpha=16,lora_dropout=0,target_modules=["q_proj","v_proj"]))
    # 未更新LoRA为基线；两组由相同原始底座初始化，固定采样顺序。
    before=exp.evaluate(model,tok,heldout,"before")
    report=dict(status="baseline_only",arm=a.arm,steps=0,promotion="not_approved",load_seconds=load)
    write(out/"metrics.json",report)
    fit=[]
    for c in planned:
        prefix=tok.encode(prompt(tok,c.question),add_special_tokens=False)
        target=tok.encode(f" {c.answer}\n{c.proof}",add_special_tokens=False)+[tok.eos_token_id]
        if not prefix or not target or len(prefix)+len(target)>MAX_CONTEXT:raise ValueError("complete context required")
        fit.append((c,prefix,target))
    opt=torch.optim.AdamW([v for v in model.parameters() if v.requires_grad],lr=2e-5)
    params=[v for v in model.parameters() if v.requires_grad]
    # 固定前后测量，余量不足不硬撑；每六步独立完整阶段。
    reserve=max(60,1.25*sum(r["seconds"] for r in before)+30)
    logs=[];start=time.monotonic();model.train()
    def save_stage():
        stage=out/("stage-%04d"%len(logs));temp=out/(".stage-%04d.tmp"%len(logs));temp.mkdir()
        model.save_pretrained(temp/"adapter",safe_serialization=True)
        digest=hashlib.sha256((temp/"adapter/adapter_model.safetensors").read_bytes()).hexdigest()
        write(temp/"metrics.json",dict(steps=len(logs),target_tokens=sum(r["tokens"] for r in logs),weight_sha256=digest,status="trained_not_evaluated"))
        temp.rename(stage)
        report.update(status="trained_not_evaluated",steps=len(logs),weight_sha256=digest,latest_stage=stage.name,
                      target_tokens=sum(r["tokens"] for r in logs),train_seconds=time.monotonic()-start)
        write(out/"metrics.json",report)
    for c,prefix,target in fit:
        exp.check()
        if exp.deadline-time.monotonic()<reserve:break
        tick=time.monotonic()
        ids=torch.tensor([prefix+target]);labels=torch.tensor([[-100]*len(prefix)+target])
        opt.zero_grad(set_to_none=True);loss=model(input_ids=ids,labels=labels,use_cache=False).loss
        if not torch.isfinite(loss):raise RuntimeError("nonfinite loss")
        loss.backward();torch.nn.utils.clip_grad_norm_(params,1.0,error_if_nonfinite=True);opt.step()
        row=dict(key=c.key,tokens=len(target),seconds=time.monotonic()-tick,loss=float(loss.detach()))
        logs.append(row);write(out/"steps.json",logs)
        print(json.dumps(dict(phase="train",arm=a.arm,step=len(logs),**row)),flush=True)
        exp.check()
        if len(logs)%6==0:save_stage()
    if not logs:return
    if report["steps"]!=len(logs):save_stage()
    after=exp.evaluate(model,tok,heldout,"after")
    gate=assess_gain(before,after,config["evaluation_keys"])
    report.update(status="evaluated_development" if len(logs)==len(planned) else "partial_updates_evaluated",
        gate=gate,peak_rss_kib_linux=peak_memory(),groups={})
    for name in ("target_dev","retention","new_family"):
        keys=[c.key for c in groups[name]]
        report["groups"][name]=assess_gain([r for r in before if r["key"] in keys],[r for r in after if r["key"] in keys],keys)
    write(out/"metrics.json",report)
    print(json.dumps(dict(phase="report",**report),ensure_ascii=False),flush=True)

if __name__=="__main__":main()
