"""证明义务纯模型监督；字段正确≠证明完整，所有权重仅开发候选。"""
import argparse,hashlib,json,re,time,random
from pathlib import Path
from fractions import Fraction
from .proof_obligation_data import dataset
from .reasoning_repair import Experiment,write,peak_memory,BASES
from .training_gain import assess_gain

MAX_NEW=256
MAX_SECONDS=40
CONTEXT=768

def score(raw,ref,complete):
    result=dict(format_ok=False,fields=[False]*3,correct=False)
    if not isinstance(raw,str) or len(ref)!=3:return result
    # 结论必须唯一且在最后一行；拒绝重复、矛盾的结构化结论。
    matches=re.findall(r"(?m)^\s*结论[：:]\s*(\[[^\n]{1,250}\])\s*$",raw)
    if len(matches)!=1 or not raw.rstrip().endswith(matches[0]):return result
    try:
        vals=json.loads(matches[0])
        if type(vals) is not list or len(vals)!=3 or any(type(x) is not str or not re.fullmatch(r"[+-]?\d{1,80}(?:/\d{1,80})?",x) for x in vals):return result
        fields=[Fraction(x)==Fraction(y) for x,y in zip(vals,ref)]
    except (ValueError,ZeroDivisionError,TypeError):return result
    return dict(format_ok=True,fields=fields,correct=bool(complete and all(fields)))

def prompt(tok,q):
    return tok.apply_chat_template([{"role":"user","content":q+"\n给出完整关键推导，不重复题目。最后一行按题目顺序写三个精确整数或分数（字符串），格式：结论：[\"整数或分数\",\"整数或分数\",\"整数或分数\"]。"}],
        tokenize=False,add_generation_prompt=True,enable_thinking=False)

def evaluate(exp,model,tok,rows,label):
    import torch
    from transformers import StoppingCriteria,StoppingCriteriaList
    from .local_training_guard import runtime_reason
    model.eval();out=[]
    eos=model.generation_config.eos_token_id;eos={eos} if isinstance(eos,int) else set(eos or [])
    if not eos:raise ValueError("EOS")
    class Guard(StoppingCriteria):
        def __call__(self,input_ids,scores,**kwargs):
            return bool(runtime_reason(exp.out) or time.monotonic()>=exp.deadline)
    for r in rows:
        exp.check()
        ids=tok(prompt(tok,r["question"]),return_tensors="pt",add_special_tokens=False).input_ids
        if ids.shape[1]+MAX_NEW>CONTEXT:raise ValueError("eval context")
        start=time.monotonic()
        with torch.inference_mode():
            seq=model.generate(ids,attention_mask=torch.ones_like(ids),max_new_tokens=MAX_NEW,
                max_time=min(MAX_SECONDS,max(.1,exp.deadline-time.monotonic())),do_sample=False,use_cache=True,
                pad_token_id=tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id,
                stopping_criteria=StoppingCriteriaList([Guard()]))
        gen=seq[0,ids.shape[1]:].tolist();complete=bool(gen and gen[-1] in eos);raw=tok.decode(gen,skip_special_tokens=True)
        row=dict(key=r["key"],domain=r["level"]+":"+r["family"],complete=complete,tokens=len(gen),seconds=time.monotonic()-start,
                 response=raw,**score(raw,r["reference"],complete))
        out.append(row);write(exp.out/(label+".json"),out)
        print(json.dumps(dict(phase=label,**{k:v for k,v in row.items() if k!="response"})),flush=True)
    return out

def summary(rows):
    return dict(n=len(rows),full=sum(r["correct"] for r in rows),field_correct=[sum(r["fields"][i] for r in rows) for i in range(3)],
        incomplete=sum(not r["complete"] for r in rows),seconds=sum(r["seconds"] for r in rows),tokens=sum(r["tokens"] for r in rows))

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",required=True,type=Path)
    p.add_argument("--audit-only",action="store_true");p.add_argument("--allow-download",action="store_true")
    a=p.parse_args();groups=dataset();out=a.out;out.mkdir(parents=True,exist_ok=False)
    hashes={name:write(out/("data-"+name+".json"),rows) for name,rows in groups.items()}
    report=dict(status="audited",counts={k:len(v) for k,v in groups.items()},data_sha256=hashes,promotion="not_approved",
        scope="authored mathematical derivations, exact structured proof obligations; not free-text proof certification or blind evaluation")
    write(out/"metrics.json",report);print(json.dumps(report),flush=True)
    if a.audit_only:return
    import torch
    from peft import LoraConfig,get_peft_model
    torch.manual_seed(42);torch.set_num_threads(2)
    exp=Experiment(out,30,a.allow_download);base,tok,load=exp.load("qwen")
    held=groups["dev"]+groups["transfer"]
    model=get_peft_model(base,LoraConfig(task_type="CAUSAL_LM",r=8,lora_alpha=16,lora_dropout=0,target_modules=["q_proj","v_proj"]))
    before=evaluate(exp,model,tok,held,"before")
    report.update(status="baseline_only",before=summary(before));write(out/"metrics.json",report)
    planned=list(groups["train"]);random.Random(42).shuffle(planned)
    fit=[]
    for r in planned:
        pre=tok.encode(prompt(tok,r["question"]),add_special_tokens=False)
        target=tok.encode(r["proof"]+"\n结论："+json.dumps(r["reference"],ensure_ascii=False,separators=(",",":")),add_special_tokens=False)+[tok.eos_token_id]
        if not pre or not target or len(pre)+len(target)>CONTEXT:raise ValueError("complete training context")
        fit.append((r,pre,target))
    write(out/"manifest.json",dict(base=BASES["qwen"],data_sha256=hashes,seed=42,context=CONTEXT,max_new=MAX_NEW,max_seconds=MAX_SECONDS,
        lr=2e-5,steps=len(fit),schedule=[r["key"] for r,_,_ in fit],eval_keys=[r["key"] for r in held]))
    params=[v for v in model.parameters() if v.requires_grad];opt=torch.optim.AdamW(params,lr=2e-5)
    reserve=max(60,1.25*sum(r["seconds"] for r in before)+30)
    logs=[];start=time.monotonic();model.train()
    def stage():
        dst=out/("stage-%04d"%len(logs));tmp=out/(".stage-%04d.tmp"%len(logs));tmp.mkdir()
        model.save_pretrained(tmp/"adapter",safe_serialization=True)
        h=hashlib.sha256((tmp/"adapter/adapter_model.safetensors").read_bytes()).hexdigest()
        meta=dict(steps=len(logs),target_tokens=sum(r["tokens"] for r in logs),weight_sha256=h,status="trained_not_evaluated")
        write(tmp/"metrics.json",meta);write(tmp/"steps.json",logs);tmp.rename(dst)
        report.update(**meta,latest_stage=dst.name,training_seconds=time.monotonic()-start)
        write(out/"metrics.json",report)
    for r,pre,target in fit:
        exp.check()
        if exp.deadline-time.monotonic()<reserve:break
        ids=torch.tensor([pre+target]);labels=torch.tensor([[-100]*len(pre)+target])
        opt.zero_grad(set_to_none=True);loss=model(input_ids=ids,labels=labels,use_cache=False).loss
        if not torch.isfinite(loss):raise RuntimeError("nonfinite loss")
        loss.backward();torch.nn.utils.clip_grad_norm_(params,1,error_if_nonfinite=True);opt.step()
        logs.append(dict(key=r["key"],tokens=len(target),loss=float(loss.detach())))
        write(out/"steps.json",logs);print(json.dumps(dict(phase="train",step=len(logs),**logs[-1])),flush=True)
        exp.check()
        if len(logs)%4==0:stage()
    if not logs:raise RuntimeError("no updates within budget")
    if report.get("steps")!=len(logs):stage()
    after=evaluate(exp,model,tok,held,"after")
    report.update(status="evaluated_development" if len(logs)==len(fit) else "partial_updates_evaluated",
        after=summary(after),gate=assess_gain(before,after,[r["key"] for r in held]),peak_rss_kib_linux=peak_memory(),splits={})
    for name in ("dev","transfer"):
        keys=[r["key"] for r in groups[name]]
        report["splits"][name]=dict(before=summary([r for r in before if r["key"] in keys]),after=summary([r for r in after if r["key"] in keys]))
    write(out/"metrics.json",report);print(json.dumps(report),flush=True)
if __name__=="__main__":main()
