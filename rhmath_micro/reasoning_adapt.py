"""纯神经数学推导SFT；与仅答案监督作等样本/更新次数对照。"""
import argparse,hashlib,json,random,re,time
from fractions import Fraction
from pathlib import Path
from .reasoning_curriculum import generate
from .compare import BASES

REASONING_BASES=dict(BASES,math=("Qwen/Qwen2.5-Math-1.5B-Instruct","ed26cc9ed72a89baf46a5fa98a1fdba10862ba75","qwen2"))

def score(response,answer,truncated):
    # 只核验最终有理数；不得将其解释为整段数学推导已证明。
    r=response.strip().replace("−","-")
    m=re.search(r"(?:^|\n)答案[：:]\s*([+-]?\d{1,80}(?:/\d{1,80})?)\s*[。]?$",r)
    try:correct=bool(m and not truncated and Fraction(m[1])==Fraction(answer))
    except (ValueError,ZeroDivisionError):correct=False
    return dict(correct=correct,format_ok=bool(m),truncated=truncated)

def prompt(tok,q):
    return tok.apply_chat_template([{"role":"user","content":q+" 请用简洁数学步骤推导，最后一行只写答案：及精确整数或最简分数。"}],tokenize=False,add_generation_prompt=True,enable_thinking=False)

def evaluate(model,tok,rows,max_new=192):
    import torch
    model.eval();out=[]
    for r in rows:
        ids=tok(prompt(tok,r["question"]),return_tensors="pt",add_special_tokens=False).input_ids
        t=time.monotonic()
        with torch.no_grad():
            seq=model.generate(ids,attention_mask=torch.ones_like(ids),max_new_tokens=max_new,do_sample=False,pad_token_id=tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id)
        gen=seq[0,ids.shape[1]:];eos=model.generation_config.eos_token_id;eos=[eos] if isinstance(eos,int) else (eos or [])
        cut=len(gen)==max_new and int(gen[-1]) not in eos
        response=tok.decode(gen,skip_special_tokens=True)
        out.append(dict(key=r["key"],topic=r["topic"],expected=r["answer"],response=response,tokens=len(gen),seconds=time.monotonic()-t,**score(response,r["answer"],cut)))
    return dict(total=len(out),correct=sum(r["correct"] for r in out),format_ok=sum(r["format_ok"] for r in out),truncated=sum(r["truncated"] for r in out),tokens=sum(r["tokens"] for r in out),seconds=sum(r["seconds"] for r in out),rows=out)

def main():
    p=argparse.ArgumentParser();p.add_argument("--mode",choices=("reasoning","answer"),required=True);p.add_argument("--base",choices=REASONING_BASES,default="qwen");p.add_argument("--out",required=True);p.add_argument("--per-topic",type=int,default=16);p.add_argument("--dtype",choices=("float32","bfloat16"),default="float32");p.add_argument("--max-new",type=int,default=192);p.add_argument("--lr",type=float,default=2e-4);p.add_argument("--dev-per-topic",type=int,default=2);a=p.parse_args()
    if not 64<=a.max_new<=768 or not 1e-6<=a.lr<=2e-4 or not 1<=a.dev_per_topic<=2:p.error("budget")
    import torch
    from transformers import AutoModelForCausalLM,AutoTokenizer
    from peft import LoraConfig,get_peft_model,PeftModel
    torch.manual_seed(42);random.seed(42);torch.set_num_threads(2)
    train=generate("train",a.per_topic,42);dev=generate("dev",2,20261208)
    if a.dev_per_topic==1:
        dev=list({r["topic"]:r for r in reversed(dev)}.values())
    if {r["key"] for r in train}&{r["key"] for r in dev}:raise RuntimeError("overlap")
    folder=Path(a.out);folder.mkdir(parents=True,exist_ok=True)
    for name,rows in (("train",train),("dev",dev)):
        (folder/(name+".jsonl")).write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in rows),encoding="utf-8")
    name,rev,arch=REASONING_BASES[a.base];kw=dict(revision=rev,trust_remote_code=False)
    tok=AutoTokenizer.from_pretrained(name,**kw)
    base=AutoModelForCausalLM.from_pretrained(name,torch_dtype=getattr(torch,a.dtype),low_cpu_mem_usage=True,**kw)
    if base.config.model_type!=arch:raise RuntimeError("architecture mismatch")
    for k in ("temperature","top_p","top_k"):setattr(base.generation_config,k,None)
    initial=evaluate(base,tok,dev,a.max_new)
    model=get_peft_model(base,LoraConfig(task_type="CAUSAL_LM",r=8,lora_alpha=16,lora_dropout=0,target_modules=["q_proj","v_proj"]))
    params=[v for v in model.parameters() if v.requires_grad];opt=torch.optim.AdamW(params,lr=a.lr)
    model.train();losses=[];tokens=0;start=time.monotonic()
    for i,r in enumerate(train):
        prefix=tok.encode(prompt(tok,r["question"]),add_special_tokens=False)
        target=r["reasoning"] if a.mode=="reasoning" else "答案："+r["answer"]
        answer=tok.encode(target,add_special_tokens=False)+[tok.eos_token_id];tokens+=len(answer)
        if len(prefix)+len(answer)>512:raise RuntimeError("context budget")
        ids=torch.tensor([prefix+answer]);labels=torch.tensor([[-100]*len(prefix)+answer])
        opt.zero_grad(set_to_none=True);loss=model(input_ids=ids,labels=labels,use_cache=False).loss
        if not torch.isfinite(loss):raise RuntimeError("nonfinite loss")
        loss.backward();torch.nn.utils.clip_grad_norm_(params,1.0);opt.step();losses.append(float(loss.detach()))
        if (i+1)%32==0:print(json.dumps(dict(step=i+1,loss=losses[-1]),ensure_ascii=False),flush=True)
    elapsed=time.monotonic()-start
    final=evaluate(model,tok,dev,a.max_new)
    adapter=folder/"adapter";model.save_pretrained(adapter,safe_serialization=True)
    restored=PeftModel.from_pretrained(model.unload(),adapter)
    reload=evaluate(restored,tok,dev[:1],a.max_new)
    if reload["rows"][0]["response"]!=final["rows"][0]["response"]:raise RuntimeError("reload mismatch")
    weight=adapter/"adapter_model.safetensors"
    report=dict(base=name,revision=rev,mode=a.mode,dtype=a.dtype,max_new=a.max_new,learning_rate=a.lr,train_total=len(train),train_target_tokens=tokens,trainable=sum(v.numel() for v in params),training_seconds=elapsed,losses=losses,
        before=initial,after=final,weight_sha256=hashlib.sha256(weight.read_bytes()).hexdigest(),weight_bytes=weight.stat().st_size,reload_first_case_matches=True,
        train_sha256=hashlib.sha256((folder/"train.jsonl").read_bytes()).hexdigest(),dev_sha256=hashlib.sha256((folder/"dev.jsonl").read_bytes()).hexdigest(),
        scope="pure neural generation, no tools/retrieval during inference; public parametric transfer development, strict final rational score only, not proof correctness")
    try:
        import resource
        report["peak_rss_kib_linux"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    except ImportError:report["peak_rss_kib_linux"]=None
    (folder/"metrics.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    summary={k:v for k,v in report.items() if k not in ("before","after","losses")}
    summary.update(before={k:v for k,v in initial.items() if k!="rows"},after={k:v for k,v in final.items() if k!="rows"})
    print(json.dumps(summary,ensure_ascii=False),flush=True)
if __name__=="__main__":main()
