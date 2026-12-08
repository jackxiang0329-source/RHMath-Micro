"""纯模型过程纠错监督，严格分别报告定位、修正、最终答案和三者全对。"""
import argparse,hashlib,json,random,re,time
from pathlib import Path
from fractions import Fraction as F
from .process_curriculum import generate
from .compare import BASES
from .math_backbone_probe import eval_score
from .reasoning_curriculum import generate as math_generate

def score(text,ref,truncated,steps):
    flags=dict(format_ok=False,localized=False,corrected=False,final_correct=False,all_correct=False)
    if truncated:return flags
    m=re.search(r"(?:^|\n)结果[：:]\s*(\{[^\n]{1,300}\})\s*$",text)
    if not m:return flags
    try:
        def unique(pairs):
            d={}
            for k,v in pairs:
                if k in d:raise ValueError("duplicate key")
                d[k]=v
            return d
        r=json.loads(m[1],object_pairs_hook=unique)
        if set(r)!={"error_step","correction","answer"} or type(r["error_step"])is not int or not 0<=r["error_step"]<=steps:return flags
        def number(v):
            if not isinstance(v,str) or not re.fullmatch(r"[+-]?\d{1,80}(?:/\d{1,80})?",v):raise ValueError("number")
            return F(v)
        ans=number(r["answer"])
        corr=r["correction"]
        if r["error_step"]==0:
            if corr!="none":return flags
        else:corr=number(corr)
        flags["format_ok"]=True
        flags["localized"]=r["error_step"]==ref["error_step"]
        flags["corrected"]=flags["localized"] and (corr=="none" if ref["error_step"]==0 else corr==F(ref["correction"]))
        flags["final_correct"]=ans==F(ref["answer"])
        flags["all_correct"]=flags["corrected"] and flags["final_correct"]
    except (ValueError,TypeError,ZeroDivisionError,KeyError):pass
    return flags

def prompt(tok,q,process=True):
    tail=('\n给出简短数学纠错过程。最后一行格式为：结果：{"error_step":整数,"correction":"精确分数或none","answer":"精确分数"}' if process else "\n独立完成数学推导，最后一行写答案：及精确整数或分数。")
    return tok.apply_chat_template([{"role":"user","content":q+tail}],tokenize=False,add_generation_prompt=True,enable_thinking=False)
def evaluate(model,tok,rows,max_new=512,process=True):
    import torch
    model.eval();out=[]
    for r in rows:
        ids=tok(prompt(tok,r["question"],process),return_tensors="pt",add_special_tokens=False).input_ids
        t=time.monotonic()
        with torch.no_grad():
            seq=model.generate(ids,attention_mask=torch.ones_like(ids),max_new_tokens=max_new,do_sample=False,pad_token_id=tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id)
        gen=seq[0,ids.shape[1]:];eos=model.generation_config.eos_token_id;eos=[eos] if isinstance(eos,int) else (eos or [])
        cut=len(gen)==max_new and int(gen[-1]) not in eos;raw=tok.decode(gen,skip_special_tokens=True)
        flags=score(raw,r["reference"],cut,r["steps"]) if process else eval_score(raw,r["answer"],cut)
        out.append(dict(key=r["key"],topic=r["topic"],response=raw,tokens=len(gen),seconds=time.monotonic()-t,truncated=cut,**{k:v for k,v in flags.items() if k!="truncated"}))
    fields=("format_ok","localized","corrected","final_correct","all_correct") if process else ("strict","relaxed","format_ok")
    return dict(total=len(out),**{k:sum(r[k] for r in out) for k in fields},truncated=sum(r["truncated"] for r in out),tokens=sum(r["tokens"] for r in out),seconds=sum(r["seconds"] for r in out),rows=out)

def main():
    p=argparse.ArgumentParser();p.add_argument("--base",choices=("qwen","minicpm"),default="qwen");p.add_argument("--out",required=True);a=p.parse_args()
    import torch
    from transformers import AutoModelForCausalLM,AutoTokenizer
    from peft import LoraConfig,get_peft_model,PeftModel
    torch.manual_seed(42);torch.set_num_threads(2)
    train=generate("train",16,42);dev=generate("dev",4,20261208)
    if {r["key"] for r in train}&{r["key"] for r in dev}:raise RuntimeError("overlap")
    # 无候选解答的独立题对照，用于检查是否仅学会纠错格式。
    independent=math_generate("dev",2,20261208)
    independent=list({r["topic"]:r for r in reversed(independent)}.values())
    name,rev,arch=BASES[a.base];kw=dict(revision=rev,trust_remote_code=False)
    tok=AutoTokenizer.from_pretrained(name,**kw);base=AutoModelForCausalLM.from_pretrained(name,torch_dtype=torch.bfloat16,low_cpu_mem_usage=True,**kw)
    if base.config.model_type!=arch:raise ValueError("architecture")
    for k in ("temperature","top_p","top_k"):setattr(base.generation_config,k,None)
    fit=[]
    for r in train:
        pre=tok.encode(prompt(tok,r["question"]),add_special_tokens=False);target=tok.encode(r["target"],add_special_tokens=False)+[tok.eos_token_id]
        if len(pre)+len(target)>1536:raise ValueError("context budget")
        fit.append((pre,target))
    out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    for k,v in (("train",train),("dev",dev),("independent",independent)):
        (out/(k+".jsonl")).write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in v),encoding="utf-8")
    before={"process":evaluate(base,tok,dev),"independent":evaluate(base,tok,independent,1024,False)}
    model=get_peft_model(base,LoraConfig(task_type="CAUSAL_LM",r=8,lora_alpha=16,lora_dropout=0,target_modules=["q_proj","v_proj"]))
    params=[v for v in model.parameters() if v.requires_grad];opt=torch.optim.AdamW(params,lr=1e-4)
    model.train();random.Random(42).shuffle(fit);losses=[];start=time.monotonic()
    for i,(pre,target) in enumerate(fit):
        ids=torch.tensor([pre+target]);labels=torch.tensor([[-100]*len(pre)+target])
        opt.zero_grad(set_to_none=True);loss=model(input_ids=ids,labels=labels,use_cache=False).loss
        if not torch.isfinite(loss):raise RuntimeError("nonfinite")
        loss.backward();torch.nn.utils.clip_grad_norm_(params,1.0);opt.step();losses.append(float(loss.detach()))
        if (i+1)%24==0:print(json.dumps(dict(step=i+1,loss=losses[-1])),flush=True)
    elapsed=time.monotonic()-start
    after={"process":evaluate(model,tok,dev),"independent":evaluate(model,tok,independent,1024,False)}
    model.save_pretrained(out/"adapter",safe_serialization=True)
    restored=PeftModel.from_pretrained(model.unload(),out/"adapter")
    replay=evaluate(restored,tok,dev[:1])
    if replay["rows"][0]["response"]!=after["process"]["rows"][0]["response"]:raise RuntimeError("reload mismatch")
    report=dict(base=name,revision=rev,train_total=len(fit),train_target_tokens=sum(len(t) for _,t in fit),training_seconds=elapsed,losses=losses,trainable=sum(v.numel() for v in params),
        weight_sha256=hashlib.sha256((out/"adapter/adapter_model.safetensors").read_bytes()).hexdigest(),reload_first_matches=True,
        before=before,after=after,scope="pure model process repair on related generated families; separate independent solution-only development; not proof certification or blind test")
    try:
        import resource
        report["peak_rss_kib_linux"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    except ImportError:report["peak_rss_kib_linux"]=None
    (out/"metrics.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({**{k:v for k,v in report.items() if k not in ("before","after","losses")},"before":{k:{x:y for x,y in v.items() if x!="rows"} for k,v in before.items()},"after":{k:{x:y for x,y in v.items() if x!="rows"} for k,v in after.items()}},ensure_ascii=False),flush=True)
if __name__=="__main__":main()
