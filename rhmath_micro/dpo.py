"""真实 CPU DPO：固定原始底座参考分数，仅更新 LoRA 参数。"""
import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
import time
from .compare import BASES
from .preference import SCHEMAS,hard_pairs,assess

def dpo_loss(chosen,rejected,ref_chosen,ref_rejected,beta):
    import torch.nn.functional as F
    return -F.logsigmoid(beta*((chosen-rejected)-(ref_chosen-ref_rejected)))

def prompt(tok,row):
    q=row["question"]+" 仅输出一行合法 JSON 数学证书，格式为 证书："+SCHEMAS[row["topic"]]+"。请将占位符替换为实际整数，不写额外解释。"
    return tok.apply_chat_template([{"role":"user","content":q}],tokenize=False,add_generation_prompt=True,enable_thinking=False)

def encode_pair(tok,row,context):
    import torch
    prefix=tok.encode(prompt(tok,row),add_special_tokens=False)
    seq=[]
    for field in ("chosen","rejected"):
        completion=tok.encode(row[field],add_special_tokens=False)+[tok.eos_token_id]
        if not prefix or not completion or len(prefix)+len(completion)>context:
            raise ValueError("context budget exceeded: "+row["key"])
        seq.append((torch.tensor([prefix+completion]),len(prefix)))
    return tuple(seq)

def logprob(model,example):
    import torch
    ids,n=example
    # Completion-only log-likelihood; include EOS. Sum rather than average,
    # as in standard sequence-level DPO.
    logits=model(input_ids=ids,use_cache=False).logits[0,n-1:-1].float()
    targets=ids[0,n:]
    return (logits.gather(1,targets[:,None]).squeeze(1)-torch.logsumexp(logits,dim=-1)).sum()

def pair_metrics(model,examples,refs):
    import torch
    model.eval()
    margins=[]
    with torch.no_grad():
        for (c,r),(rc,rr) in zip(examples,refs):
            margin=float(logprob(model,c)-logprob(model,r))
            margins.append(dict(raw=margin,relative=margin-(rc-rr)))
    return dict(total=len(margins),preferred=sum(m["raw"]>0 for m in margins),
        mean_margin=sum(m["raw"] for m in margins)/len(margins),
        mean_relative_margin=sum(m["relative"] for m in margins)/len(margins),rows=margins)

def generate_eval(model,tok,rows,max_new):
    import torch
    model.eval()
    records=[]
    start=time.monotonic()
    with torch.no_grad():
        for row in rows:
            ids=tok(prompt(tok,row),return_tensors="pt",add_special_tokens=False).input_ids
            out=model.generate(ids,attention_mask=torch.ones_like(ids),max_new_tokens=max_new,do_sample=False,
                pad_token_id=tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id)
            new=out[0,ids.shape[1]:]
            eos=model.generation_config.eos_token_id
            eos=[eos] if isinstance(eos,int) else (eos or [])
            truncated=len(new)==max_new and int(new[-1]) not in eos
            answer=tok.decode(new,skip_special_tokens=True)
            records.append(dict(topic=row["topic"],key=row["key"],generated=answer,tokens=len(new),
                truncated=truncated,valid=assess(row,answer,truncated)))
    return dict(total=len(rows),valid=sum(r["valid"] for r in records),truncated=sum(r["truncated"] for r in records),
        seconds=time.monotonic()-start,rows=records)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--base",choices=BASES,required=True)
    p.add_argument("--train-per-topic",type=int,default=2)
    p.add_argument("--dev-per-topic",type=int,default=1)
    p.add_argument("--threads",type=int,default=2)
    p.add_argument("--max-context",type=int,default=768)
    p.add_argument("--max-new",type=int,default=192)
    p.add_argument("--lr",type=float,default=1e-5)
    p.add_argument("--beta",type=float,default=0.1)
    p.add_argument("--out",required=True)
    p.add_argument("--local-only",action="store_true")
    a=p.parse_args()
    if not (1<=a.train_per_topic<=100 and 1<=a.dev_per_topic<=4 and 1<=a.threads<=8 and 256<=a.max_context<=1024 and 64<=a.max_new<=512 and 0<a.lr<=1e-4 and 0<a.beta<=1):
        p.error("invalid resource budget")
    import torch
    from transformers import AutoTokenizer,AutoModelForCausalLM
    from peft import LoraConfig,get_peft_model,PeftModel
    torch.set_num_threads(a.threads);torch.manual_seed(42)
    name,rev,arch=BASES[a.base]
    kw=dict(revision=rev,trust_remote_code=False,local_files_only=a.local_only)
    tok=AutoTokenizer.from_pretrained(name,**kw)
    base=AutoModelForCausalLM.from_pretrained(name,torch_dtype=torch.float32,low_cpu_mem_usage=True,**kw)
    if base.config.model_type!=arch: raise RuntimeError("unexpected architecture")
    for k in ("temperature","top_p","top_k"): setattr(base.generation_config,k,None)
    train=hard_pairs("train",a.train_per_topic,42)
    dev=hard_pairs("dev",a.dev_per_topic,20261212)
    if {r["key"] for r in train}&{r["key"] for r in dev}: raise RuntimeError("split leakage")
    x=[encode_pair(tok,r,a.max_context) for r in train]
    y=[encode_pair(tok,r,a.max_context) for r in dev]
    base.eval()
    # Cache fixed reference log-probabilities on CPU; no duplicate model in memory.
    def reference(examples):
        with torch.no_grad():
            return [(float(logprob(base,c)),float(logprob(base,r))) for c,r in examples]
    ref_train=reference(x);ref_dev=reference(y)
    initial=pair_metrics(base,y,ref_dev)
    gen_before=generate_eval(base,tok,dev,a.max_new)
    model=get_peft_model(base,LoraConfig(task_type="CAUSAL_LM",r=8,lora_alpha=16,lora_dropout=0,target_modules=["q_proj","v_proj"]))
    params=[v for v in model.parameters() if v.requires_grad]
    opt=torch.optim.AdamW(params,lr=a.lr)
    losses=[];start=time.monotonic()
    # Sequential completion backpropagation gives exact DPO gradient without retaining two graphs.
    # dL/dm = -beta * sigmoid(-beta*m); recompute deterministic logprobs for gradients.
    model.eval()
    for (c,r),(rc,rr) in zip(x,ref_train):
        with torch.no_grad():
            pc=logprob(model,c);pr=logprob(model,r)
            m=(pc-pr)-(rc-rr)
            value=dpo_loss(pc,pr,rc,rr,a.beta)
            slope=-a.beta*torch.sigmoid(-a.beta*m)
        opt.zero_grad(set_to_none=True)
        (slope*logprob(model,c)).backward()
        (-slope*logprob(model,r)).backward()
        if not torch.isfinite(value) or any(v.grad is not None and not torch.isfinite(v.grad).all() for v in params):
            raise RuntimeError("non-finite DPO loss/gradient")
        torch.nn.utils.clip_grad_norm_(params,1.0)
        opt.step();losses.append(float(value))
    elapsed=time.monotonic()-start
    final=pair_metrics(model,y,ref_dev)
    gen_after=generate_eval(model,tok,dev,a.max_new)
    out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    adapter=out/"adapter"
    model.save_pretrained(adapter,safe_serialization=True);tok.save_pretrained(adapter)
    restored=PeftModel.from_pretrained(model.unload(),adapter)
    restored_metrics=pair_metrics(restored,y,ref_dev)
    for b,c in zip(final["rows"],restored_metrics["rows"]):
        if abs(b["raw"]-c["raw"])>1e-4: raise RuntimeError("adapter reload score mismatch")
    w=adapter/"adapter_model.safetensors"
    report=dict(base=name,revision=rev,config=vars(a),seed=42,versions={n:importlib.metadata.version(n) for n in ("torch","transformers","peft","accelerate","huggingface-hub")},
        train_keys=[r["key"] for r in train],dev_keys=[r["key"] for r in dev],trainable=sum(v.numel() for v in params),
        losses=losses,training_seconds=elapsed,reference_train=ref_train,reference_dev=ref_dev,
        initial_preferences=initial,final_preferences=final,initial_generation=gen_before,final_generation=gen_after,
        reload_scores_match=True,adapter_bytes=w.stat().st_size,adapter_sha256=hashlib.sha256(w.read_bytes()).hexdigest(),
        scope="offline synthetic DPO, dev only; certificate validity, not free-text proof or JustRL II")
    try:
        import resource
        report["peak_rss_kib_linux"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    except ImportError: report["peak_rss_kib_linux"]=None
    (out/"metrics.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=="__main__": main()
