"""统一底座微调与成对开发评测。真实运行方可填实验账本。"""
import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
import random
import time
from .curriculum_v2 import balanced
from .scoring import score

BASES={
 "qwen":("Qwen/Qwen3-0.6B","c1899de289a04d12100db370d81485cdf75e47ca","qwen3"),
 "minicpm":("openbmb/MiniCPM5-1B","2a83ad0b2f304bdb1402b5433bd3e113df249d8a","llama"),
}

def prompt(tok,q,thinking=False):
    return tok.apply_chat_template([{"role":"user","content":q+" 请给出精确结果，最后一行写答案：及结果。"}],
        tokenize=False,add_generation_prompt=True,enable_thinking=thinking)

def evaluate(model,tok,rows,max_new,thinking):
    import torch
    model.eval()
    records=[]
    start=time.monotonic()
    with torch.no_grad():
        for kind,key,q,expected in rows:
            ids=tok(prompt(tok,q,thinking),return_tensors="pt",add_special_tokens=False).input_ids
            out=model.generate(ids,attention_mask=torch.ones_like(ids),max_new_tokens=max_new,do_sample=False,
                pad_token_id=tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id)
            new=out[0,ids.shape[1]:]
            eos=model.generation_config.eos_token_id
            eos=[eos] if isinstance(eos,int) else (eos or [])
            truncated=len(new)==max_new and int(new[-1]) not in eos
            response=tok.decode(new,skip_special_tokens=True)
            records.append({"topic":kind,"key":key,"expected":expected,"generated":response,
                "generated_tokens":len(new),**score(response,expected,truncated)})
    return {"total":len(records),"math_correct":sum(r["math_correct"] for r in records),
        "format_correct":sum(r["format_correct"] for r in records),
        "truncated":sum(r["truncated"] for r in records),"seconds":time.monotonic()-start,"rows":records}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--base",choices=BASES,required=True)
    p.add_argument("--train-per-topic",type=int,default=2)
    p.add_argument("--dev-per-topic",type=int,default=1)
    p.add_argument("--threads",type=int,default=2)
    p.add_argument("--max-new",type=int,default=64)
    p.add_argument("--thinking",action="store_true")
    p.add_argument("--local-only",action="store_true")
    p.add_argument("--out",required=True)
    args=p.parse_args()
    if not (1<=args.train_per_topic<=32 and 1<=args.dev_per_topic<=8 and 1<=args.threads<=8 and 16<=args.max_new<=256):
        p.error("budget outside supported limits")
    import torch
    from transformers import AutoTokenizer,AutoModelForCausalLM
    from peft import LoraConfig,get_peft_model,PeftModel
    torch.set_num_threads(args.threads)
    torch.manual_seed(42)
    name,rev,architecture=BASES[args.base]
    kw=dict(revision=rev,trust_remote_code=False,local_files_only=args.local_only)
    tok=AutoTokenizer.from_pretrained(name,**kw)
    base=AutoModelForCausalLM.from_pretrained(name,torch_dtype=torch.float32,low_cpu_mem_usage=True,**kw)
    if base.config.model_type!=architecture:
        raise RuntimeError("unexpected model architecture")
    for key in ("temperature","top_p","top_k"):
        setattr(base.generation_config,key,None)
    train=balanced("train",args.train_per_topic,42)
    dev=balanced("dev",args.dev_per_topic,20261209)
    initial=evaluate(base,tok,dev,args.max_new,args.thinking)
    model=get_peft_model(base,LoraConfig(task_type="CAUSAL_LM",r=8,lora_alpha=16,lora_dropout=0,target_modules=["q_proj","v_proj"]))
    params=[v for v in model.parameters() if v.requires_grad]
    opt=torch.optim.AdamW(params,lr=2e-4)
    model.train()
    losses=[]
    start=time.monotonic()
    for _,_,q,a in train:
        # 只训练答案；思考模式属于额外评测，不用虚构思维链监督。
        prefix=tok.encode(prompt(tok,q,False),add_special_tokens=False)
        answer=tok.encode("答案："+a,add_special_tokens=False)+[tok.eos_token_id]
        if len(prefix)+len(answer)>256:
            raise RuntimeError("context budget exceeded")
        ids=torch.tensor([prefix+answer])
        labels=torch.tensor([[-100]*len(prefix)+answer])
        opt.zero_grad(set_to_none=True)
        loss=model(input_ids=ids,labels=labels,use_cache=False).loss
        if not torch.isfinite(loss):
            raise RuntimeError("non-finite loss")
        loss.backward()
        torch.nn.utils.clip_grad_norm_(params,1.0)
        opt.step()
        losses.append(float(loss.detach()))
    elapsed=time.monotonic()-start
    final=evaluate(model,tok,dev,args.max_new,args.thinking)
    out=Path(args.out)
    out.mkdir(parents=True,exist_ok=True)
    adapter=out/"adapter"
    model.save_pretrained(adapter,safe_serialization=True)
    tok.save_pretrained(adapter)
    base=model.unload()
    restored=PeftModel.from_pretrained(base,adapter)
    again=evaluate(restored,tok,dev,args.max_new,args.thinking)
    if again["rows"]!=final["rows"]:
        raise RuntimeError("adapter reload mismatch")
    weight=adapter/"adapter_model.safetensors"
    report={"base":name,"revision":rev,"architecture":architecture,"seed":42,"args":vars(args),
        "versions":{n:importlib.metadata.version(n) for n in ("torch","transformers","peft","accelerate","huggingface-hub")},
        "train_keys":[r[1] for r in train],"trainable":sum(v.numel() for v in params),
        "parameters":sum(v.numel() for v in restored.parameters()),"losses":losses,"training_seconds":elapsed,
        "baseline":initial,"adapted":final,"reload_matches":True,"adapter_bytes":weight.stat().st_size,
        "adapter_sha256":hashlib.sha256(weight.read_bytes()).hexdigest(),"scope":"balanced dev only, not blind test"}
    try:
        import resource
        report["peak_rss_kib_linux"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    except ImportError:
        report["peak_rss_kib_linux"]=None
    (out/"metrics.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=="__main__":
    main()
