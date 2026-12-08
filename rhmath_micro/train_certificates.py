"""低学习率推导+可验证证书监督训练。仅报告真实开发集证书成绩。"""
import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
import time
from .certificates import balanced
from .certificate_score import score
from .compare import BASES

def prompt(tok,row):
    schema={"bezout":"[d,s,t]","crt":"[x,M]","polynomial":"[[Q系数],[R系数]]","matrix_inverse":"[D,[B的四个元素]]"}[row["topic"]]
    q=row["question"]+" 请给出简明推导，最后一行严格输出证书："+schema+"（用实际整数替换占位符，合法 JSON）。"
    return tok.apply_chat_template([{"role":"user","content":q}],tokenize=False,add_generation_prompt=True,enable_thinking=False)

def target(row):
    return row["trace"]+"\n证书："+json.dumps(row["certificate"],ensure_ascii=False,separators=(",",":"))

def evaluate(model,tok,rows,max_new):
    import torch
    model.eval()
    records=[]
    start=time.monotonic()
    with torch.no_grad():
        for row in rows:
            ids=tok(prompt(tok,row),return_tensors="pt",add_special_tokens=False).input_ids
            out=model.generate(ids,attention_mask=torch.ones_like(ids),max_new_tokens=max_new,do_sample=False,pad_token_id=tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id)
            new=out[0,ids.shape[1]:]
            eos=model.generation_config.eos_token_id
            eos=[eos] if isinstance(eos,int) else (eos or [])
            truncated=len(new)==max_new and int(new[-1]) not in eos
            answer=tok.decode(new,skip_special_tokens=True)
            records.append(dict(topic=row["topic"],key=row["key"],generated=answer,generated_tokens=len(new),
                truncated=truncated,certificate_valid=score(answer,row,truncated)))
    return dict(total=len(rows),valid=sum(r["certificate_valid"] for r in records),truncated=sum(r["truncated"] for r in records),
        seconds=time.monotonic()-start,rows=records)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--base",choices=BASES,required=True)
    p.add_argument("--train-per-topic",type=int,default=8)
    p.add_argument("--dev-per-topic",type=int,default=1)
    p.add_argument("--threads",type=int,default=2)
    p.add_argument("--max-new",type=int,default=256)
    p.add_argument("--max-context",type=int,default=512)
    p.add_argument("--lr",type=float,default=2e-5)
    p.add_argument("--out",required=True)
    p.add_argument("--local-only",action="store_true")
    a=p.parse_args()
    if not (1<=a.train_per_topic<=200 and 1<=a.dev_per_topic<=8 and 1<=a.threads<=8 and 64<=a.max_new<=512 and 128<=a.max_context<=768 and 0<a.lr<=1e-4):
        p.error("invalid experiment budget")
    import torch
    from transformers import AutoTokenizer,AutoModelForCausalLM
    from peft import LoraConfig,get_peft_model,PeftModel
    torch.set_num_threads(a.threads)
    torch.manual_seed(42)
    name,rev,arch=BASES[a.base]
    kw=dict(revision=rev,trust_remote_code=False,local_files_only=a.local_only)
    tok=AutoTokenizer.from_pretrained(name,**kw)
    base=AutoModelForCausalLM.from_pretrained(name,torch_dtype=torch.float32,low_cpu_mem_usage=True,**kw)
    if base.config.model_type!=arch: raise RuntimeError("unexpected architecture")
    for k in ("temperature","top_p","top_k"): setattr(base.generation_config,k,None)
    train=balanced("train",a.train_per_topic,42)
    dev=balanced("dev",a.dev_per_topic,20261210)
    if {r["key"] for r in train}&{r["key"] for r in dev}: raise RuntimeError("split leakage")
    # 预检长度，禁止静默截断监督内容。
    encoded=[]
    for row in train:
        prefix=tok.encode(prompt(tok,row),add_special_tokens=False)
        suffix=tok.encode(target(row),add_special_tokens=False)+[tok.eos_token_id]
        if len(prefix)+len(suffix)>a.max_context: raise RuntimeError(f"sample exceeds budget {row['key']}")
        encoded.append((torch.tensor([prefix+suffix]),torch.tensor([[-100]*len(prefix)+suffix])))
    before=evaluate(base,tok,dev,a.max_new)
    model=get_peft_model(base,LoraConfig(task_type="CAUSAL_LM",r=8,lora_alpha=16,lora_dropout=0,target_modules=["q_proj","v_proj"]))
    params=[x for x in model.parameters() if x.requires_grad]
    opt=torch.optim.AdamW(params,lr=a.lr)
    losses=[]
    start=time.monotonic()
    model.train()
    for ids,labels in encoded:
        opt.zero_grad(set_to_none=True)
        loss=model(input_ids=ids,labels=labels,use_cache=False).loss
        if not torch.isfinite(loss): raise RuntimeError("nonfinite loss")
        loss.backward()
        torch.nn.utils.clip_grad_norm_(params,1.0)
        opt.step()
        losses.append(float(loss.detach()))
    elapsed=time.monotonic()-start
    after=evaluate(model,tok,dev,a.max_new)
    out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    adapter=out/"adapter"
    model.save_pretrained(adapter,safe_serialization=True)
    tok.save_pretrained(adapter)
    restored=PeftModel.from_pretrained(model.unload(),adapter)
    reloaded=evaluate(restored,tok,dev,a.max_new)
    if reloaded["rows"]!=after["rows"]: raise RuntimeError("adapter reload mismatch")
    w=adapter/"adapter_model.safetensors"
    report=dict(base=name,revision=rev,config=vars(a),seed=42,versions={n:importlib.metadata.version(n) for n in ("torch","transformers","peft","accelerate","huggingface-hub")},
        train_keys=[r["key"] for r in train],trainable=sum(x.numel() for x in params),
        parameters=sum(x.numel() for x in restored.parameters()),losses=losses,training_seconds=elapsed,
        baseline=before,adapted=after,reload_matches=True,adapter_bytes=w.stat().st_size,
        adapter_sha256=hashlib.sha256(w.read_bytes()).hexdigest(),scope="certificate validity only; free-text reasoning not formally verified; dev not blind")
    try:
        import resource
        report["peak_rss_kib_linux"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    except ImportError: report["peak_rss_kib_linux"]=None
    (out/"metrics.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=="__main__": main()
