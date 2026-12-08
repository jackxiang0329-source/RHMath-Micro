"""有限预算 CPU LoRA；保存上游版本、适配器与基线对照。"""
import argparse
import hashlib
import json
from pathlib import Path
import random
import time
import torch
from .curriculum import generate, correct

MODEL="Qwen/Qwen3-0.6B"
REVISION="c1899de289a04d12100db370d81485cdf75e47ca"

def prompt(tokenizer,question):
    return tokenizer.apply_chat_template([{"role":"user","content":question+" 只输出答案：及精确结果，不输出过程。"}],
        tokenize=False,add_generation_prompt=True,enable_thinking=False)

def sample(tokenizer,row,max_length):
    p=tokenizer.encode(prompt(tokenizer,row[2]),add_special_tokens=False)
    a=tokenizer.encode("答案："+row[3],add_special_tokens=False)+[tokenizer.eos_token_id]
    if len(p)+len(a)>max_length:
        raise ValueError("sample exceeds context; no silent truncation")
    ids=torch.tensor([p+a])
    labels=torch.tensor([[-100]*len(p)+a])
    return ids,labels

@torch.no_grad()
def evaluate(model,tokenizer,rows,max_new):
    model.eval()
    results=[]
    for kind,key,q,a in rows:
        ids=tokenizer(prompt(tokenizer,q),return_tensors="pt",add_special_tokens=False).input_ids
        out=model.generate(ids,attention_mask=torch.ones_like(ids),max_new_tokens=max_new,
            do_sample=False,pad_token_id=tokenizer.eos_token_id)
        response=tokenizer.decode(out[0,ids.shape[1]:],skip_special_tokens=True)
        results.append({"kind":kind,"key":key,"expected":a,"generated":response,"correct":correct(response,a)})
    return {"correct":sum(r["correct"] for r in results),"total":len(results),"rows":results}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--steps",type=int,default=8)
    p.add_argument("--dev",type=int,default=8)
    p.add_argument("--threads",type=int,default=2)
    p.add_argument("--max-length",type=int,default=256)
    p.add_argument("--max-new",type=int,default=48)
    p.add_argument("--out",default="artifacts/adapt")
    p.add_argument("--local-only",action="store_true")
    args=p.parse_args()
    if not (1<=args.steps<=1000 and 1<=args.dev<=128 and 1<=args.threads<=8 and 64<=args.max_length<=512 and 8<=args.max_new<=128):
        p.error("budget outside supported limits")
    from transformers import AutoTokenizer, AutoModelForCausalLM
    from peft import LoraConfig,get_peft_model,PeftModel
    torch.set_num_threads(args.threads)
    torch.manual_seed(42)
    rng=random.Random(42)
    tokenizer=AutoTokenizer.from_pretrained(MODEL,revision=REVISION,trust_remote_code=False,local_files_only=args.local_only)
    base=AutoModelForCausalLM.from_pretrained(MODEL,revision=REVISION,trust_remote_code=False,
        local_files_only=args.local_only,torch_dtype=torch.float32,low_cpu_mem_usage=True)
    base.generation_config.temperature=None
    base.generation_config.top_p=None
    base.generation_config.top_k=None
    rows=generate("train",max(128,args.steps),42)
    dev=generate("dev",args.dev,20261208)
    initial=evaluate(base,tokenizer,dev,args.max_new)
    model=get_peft_model(base,LoraConfig(task_type="CAUSAL_LM",r=8,lora_alpha=16,lora_dropout=0,
        target_modules=["q_proj","v_proj"]))
    trainable=[v for v in model.parameters() if v.requires_grad]
    opt=torch.optim.AdamW(trainable,lr=2e-4)
    model.train()
    losses=[]
    start=time.monotonic()
    for row in rng.sample(rows,args.steps):
        ids,labels=sample(tokenizer,row,args.max_length)
        opt.zero_grad(set_to_none=True)
        loss=model(input_ids=ids,labels=labels,use_cache=False).loss
        if not torch.isfinite(loss):
            raise RuntimeError("nonfinite loss")
        loss.backward()
        torch.nn.utils.clip_grad_norm_(trainable,1)
        opt.step()
        losses.append(float(loss.detach()))
    seconds=time.monotonic()-start
    after=evaluate(model,tokenizer,dev,args.max_new)
    out=Path(args.out)
    out.mkdir(parents=True,exist_ok=True)
    adapter=out/"adapter"
    model.save_pretrained(adapter,safe_serialization=True)
    tokenizer.save_pretrained(adapter)
    # 不合并权重；保存可重载适配器，独立核查序列化。
    model.unload()
    reloaded=PeftModel.from_pretrained(base,adapter)
    reload_result=evaluate(reloaded,tokenizer,dev,args.max_new)
    if after!=reload_result:
        raise RuntimeError("adapter reload mismatch")
    weight=adapter/"adapter_model.safetensors"
    report={"base_model":MODEL,"revision":REVISION,"seed":42,"config":vars(args),
        "trainable":sum(v.numel() for v in trainable),"total_parameters":sum(v.numel() for v in reloaded.parameters()),
        "train_keys":[r[1] for r in rows],"losses":losses,"train_seconds":seconds,"initial_dev":initial,
        "final_dev":after,"reload_matches":True,"adapter_bytes":weight.stat().st_size,
        "adapter_sha256":hashlib.sha256(weight.read_bytes()).hexdigest(),"scope":"development only; no blind test"}
    try:
        import resource
        report["peak_rss_kib_linux"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    except ImportError:
        report["peak_rss_kib_linux"]=None
    (out/"metrics.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=="__main__":
    main()
