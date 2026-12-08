"""CPU LoRA 专项数学计划训练：同一模型、同一开发集、训练前后对照。"""
import argparse,hashlib,json,time
from pathlib import Path
from .academic_planner import CASES,NEGATIVE,SCHEMAS,prompt,candidate
from .planner_curriculum import generate
from .compare import BASES

def evaluate(model,tok,max_new,cases=CASES,negative=NEGATIVE):
    import torch
    model.eval();rows=[]
    for i,q,op,params,expected in [*cases,*[(i,q,None,None,None) for i,q in negative]]:
        ids=tok(prompt(tok,q),return_tensors="pt",add_special_tokens=False).input_ids
        start=time.monotonic()
        with torch.no_grad():
            out=model.generate(ids,attention_mask=torch.ones_like(ids),max_new_tokens=max_new,do_sample=False,pad_token_id=tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id)
        new=out[0,ids.shape[1]:]
        eos=model.generation_config.eos_token_id;eos=[eos] if isinstance(eos,int) else (eos or [])
        truncated=len(new)==max_new and int(new[-1]) not in eos
        raw=tok.decode(new,skip_special_tokens=True);c=candidate(raw,truncated)
        rows.append(dict(id=i,raw=raw,candidate=c,tokens=len(new),seconds=time.monotonic()-start,truncated=truncated,
          positive=op is not None,exact_plan=op is not None and c.get("plan")==dict(operation=op,parameters=params),
          correct=op is not None and c.get("status")=="candidate_only" and c["tool_result"].get("answer")==expected,
          wrong_candidate=op is None and c.get("status")=="candidate_only"))
    pos=[r for r in rows if r["positive"]];neg=[r for r in rows if not r["positive"]]
    return dict(total=len(pos),exact_plan=sum(r["exact_plan"] for r in pos),candidate_correct=sum(r["correct"] for r in pos),
      candidate_count=sum(r["candidate"]["status"]=="candidate_only" for r in pos),negative_total=len(neg),
      negative_wrong_candidate=sum(r["wrong_candidate"] for r in neg),truncated=sum(r["truncated"] for r in rows),
      seconds=sum(r["seconds"] for r in rows),tokens=sum(r["tokens"] for r in rows),rows=rows)

def main():
    p=argparse.ArgumentParser();p.add_argument("--per-topic",type=int,default=12);p.add_argument("--out",required=True);p.add_argument("--local-only",action="store_true");a=p.parse_args()
    import torch
    from transformers import AutoModelForCausalLM,AutoTokenizer
    from peft import LoraConfig,get_peft_model,PeftModel
    torch.set_num_threads(2);torch.manual_seed(42)
    name,rev,arch=BASES["qwen"];kw=dict(revision=rev,trust_remote_code=False,local_files_only=a.local_only)
    tok=AutoTokenizer.from_pretrained(name,**kw)
    base=AutoModelForCausalLM.from_pretrained(name,torch_dtype=torch.float32,low_cpu_mem_usage=True,**kw)
    if base.config.model_type!=arch:raise RuntimeError("architecture mismatch")
    for k in ("temperature","top_p","top_k"):setattr(base.generation_config,k,None)
    rows=generate(a.per_topic);out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    (out/"train.jsonl").write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in rows),encoding="utf-8")
    before=evaluate(base,tok,192)
    model=get_peft_model(base,LoraConfig(task_type="CAUSAL_LM",r=8,lora_alpha=16,lora_dropout=0,target_modules=["q_proj","v_proj"]))
    params=[v for v in model.parameters() if v.requires_grad];opt=torch.optim.AdamW(params,lr=2e-4)
    model.train();losses=[];start=time.monotonic()
    for r in rows:
        prefix=tok.encode(prompt(tok,r["question"]),add_special_tokens=False)
        target=json.dumps(r["plan"],ensure_ascii=False,separators=(",",":"))
        answer=tok.encode(target,add_special_tokens=False)+[tok.eos_token_id]
        if len(prefix)+len(answer)>768:raise RuntimeError("context budget")
        ids=torch.tensor([prefix+answer]);labels=torch.tensor([[-100]*len(prefix)+answer])
        opt.zero_grad(set_to_none=True);loss=model(input_ids=ids,labels=labels,use_cache=False).loss
        if not torch.isfinite(loss):raise RuntimeError("nonfinite loss")
        loss.backward();torch.nn.utils.clip_grad_norm_(params,1.0);opt.step()
        losses.append(float(loss.detach()))
    train_seconds=time.monotonic()-start
    after=evaluate(model,tok,192)
    adapter=out/"adapter";model.save_pretrained(adapter,safe_serialization=True)
    # 重载只核对首条开发题生成，不声称全开发集重载一致。
    restored=PeftModel.from_pretrained(model.unload(),adapter);restored.eval()
    q=CASES[0][1];ids=tok(prompt(tok,q),return_tensors="pt",add_special_tokens=False).input_ids
    with torch.no_grad():
        output=restored.generate(ids,attention_mask=torch.ones_like(ids),max_new_tokens=192,do_sample=False,pad_token_id=tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id)
    if tok.decode(output[0,ids.shape[1]:],skip_special_tokens=True)!=after["rows"][0]["raw"]:raise RuntimeError("reload mismatch")
    weight=adapter/"adapter_model.safetensors"
    report=dict(base=name,revision=rev,train_total=len(rows),train_positive=sum(r["plan"]["operation"]!="abstain" for r in rows),train_negative=sum(r["plan"]["operation"]=="abstain" for r in rows),trainable=sum(v.numel() for v in params),training_seconds=train_seconds,losses=losses,
      before=before,after=after,weight_bytes=weight.stat().st_size,weight_sha256=hashlib.sha256(weight.read_bytes()).hexdigest(),reload_first_case_matches=True,
      train_sha256=hashlib.sha256((out/"train.jsonl").read_bytes()).hexdigest(),scope="related public development cases, no blind test; candidate answers are not semantic verification")
    try:
        import resource
        report["peak_rss_kib_linux"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    except ImportError:report["peak_rss_kib_linux"]=None
    (out/"metrics.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    summary={k:v for k,v in report.items() if k not in ("before","after","losses")}
    summary.update(before={k:v for k,v in before.items() if k!="rows"},after={k:v for k,v in after.items() if k!="rows"},first_loss=losses[0],last_loss=losses[-1])
    print(json.dumps(summary,ensure_ascii=False))
if __name__=="__main__":main()
