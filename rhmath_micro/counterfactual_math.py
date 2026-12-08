"""成对条件推理SFT：同一次更新学习两个反事实，评测双方同时正确。"""
import argparse,hashlib,json,random,time
from dataclasses import asdict
from pathlib import Path
from .counterfactual_math_data import dataset
from .reasoning_repair import Experiment,BASES,prompt,write,summarise,peak_memory,MAX_CONTEXT,MAX_NEW
from .training_gain import assess_gain

def pair_metrics(rows,pairs):
    index={r["key"]:r for r in rows}
    if len(index)!=len(rows) or any(c.key not in index for p in pairs for c in p):raise ValueError("incomplete paired assessment")
    return dict(pairs=len(pairs),both_complete_correct=sum(all(index[c.key]["correct"] for c in p) for p in pairs),
        both_answer_correct=sum(all(index[c.key]["answer_correct"] for c in p) for p in pairs),
        same_parsed_answer=sum(index[p[0].key]["parsed"] is not None and index[p[0].key]["parsed"]==index[p[1].key]["parsed"] for p in pairs),
        first_correct=sum(index[p[0].key]["correct"] for p in pairs),second_correct=sum(index[p[1].key]["correct"] for p in pairs))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True);p.add_argument("--audit-only",action="store_true")
    p.add_argument("--allow-download",action="store_true");a=p.parse_args()
    train,dev,retention=dataset();held=[c for pair in dev for c in pair]+retention
    out=a.out;out.mkdir(parents=True,exist_ok=False)
    hashes={k:write(out/(k+".json"),v) for k,v in (("train",[[asdict(c) for c in pair] for pair in train]),
        ("dev",[[asdict(c) for c in pair] for pair in dev]),("retention",[asdict(c) for c in retention]))}
    order=list(range(len(train)));random.Random(42).shuffle(order)
    config=dict(base=BASES["math"],data_sha256=hashes,steps=len(train),schedule=[[c.key for c in train[i]] for i in order],
        keys=[c.key for c in held],seed=42,threads=2,dtype="bfloat16",lr=2e-5,context=MAX_CONTEXT,max_new=MAX_NEW)
    report=dict(status="audited",promotion="not_approved",counts=dict(training_pairs=len(train),training_trajectories=2*len(train),development_pairs=len(dev),retention=len(retention)),
        scope="authored counterfactual scalar problems; exact answer plus EOS not proof certification or causal comparison with historical SFT")
    write(out/"manifest.json",config);write(out/"metrics.json",report);print(json.dumps(report),flush=True)
    if a.audit_only:return
    import torch
    from peft import LoraConfig,get_peft_model
    torch.manual_seed(42);torch.set_num_threads(2)
    exp=Experiment(out,40,a.allow_download);base,tok,_=exp.load("math")
    fit=[]
    for pair in train:
        encoded=[]
        for c in pair:
            pre=tok.encode(prompt(tok,c.question),add_special_tokens=False)
            target=tok.encode(" "+c.answer+"\n"+c.proof,add_special_tokens=False)+[tok.eos_token_id]
            if not pre or not target or len(pre)+len(target)>MAX_CONTEXT:raise ValueError("complete context")
            encoded.append((c,pre,target))
        fit.append(encoded)
    model=get_peft_model(base,LoraConfig(task_type="CAUSAL_LM",r=8,lora_alpha=16,lora_dropout=0,target_modules=["q_proj","v_proj"]))
    before=exp.evaluate(model,tok,held,"before")
    report.update(status="baseline_only",before=summarise(before),condition_before=pair_metrics(before,dev))
    write(out/"metrics.json",report)
    params=[v for v in model.parameters() if v.requires_grad];opt=torch.optim.AdamW(params,lr=2e-5)
    reserve=max(90,1.3*sum(r["seconds"] for r in before)+30);logs=[];start=time.monotonic();model.train()
    def stage():
        dst=out/("stage-%04d"%len(logs));tmp=out/(".stage-%04d.tmp"%len(logs));tmp.mkdir()
        model.save_pretrained(tmp/"adapter",safe_serialization=True)
        h=hashlib.sha256((tmp/"adapter/adapter_model.safetensors").read_bytes()).hexdigest()
        meta=dict(status="trained_not_evaluated",steps=len(logs),target_tokens=sum(r["tokens"] for r in logs),weight_sha256=h)
        write(tmp/"metrics.json",meta);write(tmp/"steps.json",logs);tmp.rename(dst)
        report.update(**meta,latest_stage=dst.name,training_seconds=time.monotonic()-start);write(out/"metrics.json",report)
    for i in order:
        exp.check()
        if exp.deadline-time.monotonic()<reserve:break
        opt.zero_grad(set_to_none=True);losses=[];tokens=0
        # 两条轨迹各半损失；顺序回传，完成双方才更新。
        for c,pre,target in fit[i]:
            exp.check()
            ids=torch.tensor([pre+target]);labels=torch.tensor([[-100]*len(pre)+target])
            loss=model(input_ids=ids,labels=labels,use_cache=False).loss
            if not torch.isfinite(loss):raise RuntimeError("nonfinite loss")
            (loss/2).backward();losses.append(float(loss.detach()));tokens+=len(target)
        exp.check();torch.nn.utils.clip_grad_norm_(params,1,error_if_nonfinite=True);opt.step()
        logs.append(dict(keys=[c.key for c in train[i]],tokens=tokens,loss=sum(losses)/2))
        write(out/"steps.json",logs);print(json.dumps(dict(phase="update",step=len(logs),**logs[-1])),flush=True)
        exp.check()
        if len(logs)%4==0:stage()
    if not logs:raise RuntimeError("no updates")
    if report.get("steps")!=len(logs):stage()
    after=exp.evaluate(model,tok,held,"after")
    gate=assess_gain(before,after,config["keys"])
    lost=[r["key"] for r,s in zip(before,after) if r["answer_correct"] and not s["answer_correct"]]
    if lost and gate["decision"]!="incomplete":gate["decision"]="reject_regression";gate["reasons"].append("answer_only_correctness_lost")
    report.update(status="evaluated_development" if len(logs)==len(train) else "partial_updates_evaluated",
        gate=gate,answer_only_lost=lost,after=summarise(after),condition_after=pair_metrics(after,dev),
        peak_rss_kib_linux=peak_memory(),retention=dict(before=summarise(before[-len(retention):]),after=summarise(after[-len(retention):])))
    write(out/"metrics.json",report);print(json.dumps(report),flush=True)
    if len(logs)!=len(train):raise SystemExit(2)
if __name__=="__main__":main()
