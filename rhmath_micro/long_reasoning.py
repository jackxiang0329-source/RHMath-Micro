"""纯模型长推理预算与实测；不改写位置编码，不注入参考答案。"""
import argparse,json,time,hashlib,re,math
from pathlib import Path
from .math_backbone_probe import MODELS,eval_score
from .reasoning_curriculum import generate

# 保守采用官方模型卡上限，并与实际固定版本配置取较小者。
CONTEXT={"qwen":32768,"minicpm":131072,"math":4096}
MODES={"fast":2048,"standard":8192,"deep":32768,"max":65536}

def budget(base,config,prompt_tokens,new_tokens,kv_gib=8):
    if base not in CONTEXT or type(prompt_tokens)is not int or prompt_tokens<1 or type(new_tokens)is not int or not 1<=new_tokens<=65536:
        raise ValueError("invalid token budget")
    cap=min(CONTEXT[base],int(config.max_position_embeddings))
    total=prompt_tokens+new_tokens
    if total>cap:raise ValueError(f"requested context {total} exceeds supported {cap}; choose a compatible base or explicitly reduce output")
    # BF16 K/V、单序列的理想全注意力缓存估算，不包含权重、临时张量、框架、系统。
    heads=int(config.num_key_value_heads)
    dim=getattr(config,"head_dim",None) or config.hidden_size//config.num_attention_heads
    per_token=2*int(config.num_hidden_layers)*heads*int(dim)*2
    estimate=total*per_token
    if not 0<kv_gib<=12 or estimate>kv_gib*1024**3:raise ValueError("estimated KV cache exceeds configured limit")
    return dict(context_limit=cap,prompt_tokens=prompt_tokens,max_new_tokens=new_tokens,total_budget=total,kv_bytes_per_token=per_token,kv_estimated_bytes=estimate,kv_limit_gib=kv_gib)

def sample_rows():
    rows=generate("dev",2,20261208)
    return [next(r for r in rows if r["topic"]==t) for t in ("calculus","markov")]

TASKS={
    "rational":"请独立完成数学推导并检查结果，不使用外部工具。最后一行写答案：及精确整数或分数。",
    "general":"请独立求解原题，不使用外部工具。明确条件、定义域及必要假设，给出严谨数学推导、符号或精确结果，并检查是否覆盖原题全部要求。不要强制把非数值问题转成数值。",
    "proof":"请独立证明或反驳原命题，不使用外部工具。明确量词、假设与目标，必要时构造引理，给出完整逻辑论证。若命题不成立，给出反例；若无法完成，明确未证明的步骤，不宣称已证。"
}

def make_prompt(tok,question,base,thinking,task="rational"):
    if thinking=="on" and base!="qwen":raise ValueError("explicit thinking switch only validated for Qwen")
    if task not in TASKS:raise ValueError("unknown task")
    kw={} if thinking=="native" else {"enable_thinking":thinking=="on"}
    return tok.apply_chat_template([{"role":"user","content":question+"\n"+TASKS[task]}],tokenize=False,add_generation_prompt=True,**kw)

def adapter_info(path,manifest,base):
    """Manifest must identify the exact base and file digest; local safetensors only."""
    if not path or not manifest:raise ValueError("adapter and manifest required together")
    root=Path(path).expanduser().resolve();m=Path(manifest).expanduser().resolve()
    if not root.is_dir() or not m.is_file() or m.stat().st_size>100_000:raise ValueError("invalid local adapter manifest")
    data=json.loads(m.read_text(encoding="utf-8"))
    name,revision,_=MODELS[base]
    expected=data.get("weight_sha256")
    if data.get("base")!=name or data.get("base_revision",data.get("revision"))!=revision or not isinstance(expected,str) or not re.fullmatch(r"[0-9a-f]{64}",expected):raise ValueError("adapter base/revision/digest mismatch")
    w=root/"adapter_model.safetensors";cfg=root/"adapter_config.json"
    if not w.is_file() or w.is_symlink() or not cfg.is_file() or cfg.is_symlink() or not 0<w.stat().st_size<=200_000_000 or cfg.stat().st_size>100_000:raise ValueError("unsafe adapter files")
    if hashlib.sha256(w.read_bytes()).hexdigest()!=expected:raise ValueError("adapter weight checksum")
    conf=json.loads(cfg.read_text(encoding="utf-8"))
    if conf.get("base_model_name_or_path")!=name or conf.get("peft_type")!="LORA" or conf.get("task_type")!="CAUSAL_LM" or conf.get("revision") not in (None,revision):raise ValueError("unexpected adapter config")
    if (root/"adapter_model.bin").exists():raise ValueError("pickle adapter prohibited")
    return root,dict(base=name,revision=revision,weight_sha256=expected,config_sha256=hashlib.sha256(cfg.read_bytes()).hexdigest(),scope="local verified weight file; mathematical ability not certified by digest")

def score_budgets(tokens,tok,eos,expected,bounds):
    result={}
    for b in bounds:
        prefix=tokens[:b]
        complete=bool(prefix and prefix[-1] in eos and len(tokens)<=b)
        response=tok.decode(prefix,skip_special_tokens=True)
        result[str(b)]=dict(tokens=len(prefix),completed=complete,**eval_score(response,expected,not complete))
    return result

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--base",choices=("qwen","minicpm","math"),required=True)
    p.add_argument("--thinking",choices=("on","off","native"),default="native")
    p.add_argument("--mode",choices=MODES,default="fast")
    p.add_argument("--max-new",type=int)
    p.add_argument("--kv-gib",type=float,default=8)
    p.add_argument("--allow-download",action="store_true")
    p.add_argument("--question")
    p.add_argument("--task",choices=("auto",*TASKS),default="auto")
    p.add_argument("--adapter")
    p.add_argument("--adapter-manifest")
    p.add_argument("--threads",type=int,default=2)
    p.add_argument("--max-seconds",type=float,default=0,help="soft generation deadline checked after tokens; 0 disables")
    p.add_argument("--out",required=True)
    a=p.parse_args();n=a.max_new if a.max_new is not None else MODES[a.mode]
    if not 1<=n<=65536:p.error("max-new must be 1..65536")
    if n>=CONTEXT[a.base]:p.error("output alone exceeds or fills supported context; reserve prompt space")
    if a.question is not None and not 1<=len(a.question)<=200000:p.error("question length")
    if not 1<=a.threads<=16 or not math.isfinite(a.max_seconds) or not 0<=a.max_seconds<=86400:p.error("resource budget")
    task=("rational" if a.question is None else "general") if a.task=="auto" else a.task
    if a.question is None and task!="rational":p.error("built-in benchmark requires rational task")
    if bool(a.adapter)!=bool(a.adapter_manifest):p.error("adapter and manifest required together")
    adapter,adapter_meta=adapter_info(a.adapter,a.adapter_manifest,a.base) if a.adapter else (None,None)
    import torch
    from transformers import AutoTokenizer,AutoConfig,AutoModelForCausalLM,StoppingCriteria,StoppingCriteriaList
    torch.set_num_threads(a.threads);torch.manual_seed(42)
    name,rev,arch=MODELS[a.base];kw=dict(revision=rev,trust_remote_code=False,local_files_only=not a.allow_download)
    cfg=AutoConfig.from_pretrained(name,**kw);tok=AutoTokenizer.from_pretrained(name,**kw)
    if cfg.model_type!=arch:raise ValueError("architecture mismatch")
    rows=sample_rows() if a.question is None else [dict(key="user",topic="user",question=a.question)]
    inputs=[]
    for r in rows:
        ids=tok(make_prompt(tok,r["question"],a.base,a.thinking,task),return_tensors="pt",add_special_tokens=False).input_ids
        b=budget(a.base,cfg,ids.shape[1],n,a.kv_gib)
        inputs.append((r,ids,b))
    out=Path(a.out);out.parent.mkdir(parents=True,exist_ok=True)
    t=time.monotonic();model=AutoModelForCausalLM.from_pretrained(name,torch_dtype=torch.bfloat16,low_cpu_mem_usage=True,**kw)
    if adapter:
        from peft import PeftModel
        model=PeftModel.from_pretrained(model,adapter,is_trainable=False,local_files_only=True)
    model.eval()
    load_seconds=time.monotonic()-t
    for k in ("temperature","top_p","top_k"):setattr(model.generation_config,k,None)
    eos=model.generation_config.eos_token_id;eos={eos} if isinstance(eos,int) else set(eos or [])
    if not eos:raise ValueError("missing stop token")
    bounds=sorted({b for b in (256,512,1024,2048,4096,8192,16384,32768,65536,n) if b<=n})
    class Deadline(StoppingCriteria):
        def __init__(self,seconds):self.end=time.monotonic()+seconds;self.expired=False
        def __call__(self,input_ids,scores,**kwargs):
            self.expired=time.monotonic()>=self.end
            return self.expired
    result=[]
    for r,ids,b in inputs:
        t=time.monotonic()
        deadline=Deadline(a.max_seconds) if a.max_seconds else None
        extra={"stopping_criteria":StoppingCriteriaList([deadline])} if deadline else {}
        with torch.no_grad():
            seq=model.generate(ids,attention_mask=torch.ones_like(ids),max_new_tokens=n,do_sample=False,use_cache=True,pad_token_id=tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id,**extra)
        tokens=seq[0,ids.shape[1]:].tolist();seconds=time.monotonic()-t
        text=tok.decode(tokens,skip_special_tokens=True)
        complete=bool(tokens and tokens[-1] in eos)
        stop="eos" if complete else "soft_deadline" if deadline and deadline.expired else "token_limit" if len(tokens)==n else "other"
        row=dict(key=r["key"],topic=r["topic"],budget=b,generated=len(tokens),completed=complete,stop_reason=stop,seconds=seconds,response=text)
        if "answer" in r:row["budget_scores"]=score_budgets(tokens,tok,eos,r["answer"],bounds)
        result.append(row)
        print(json.dumps({k:v for k,v in row.items() if k!="response"},ensure_ascii=False),flush=True)
    report=dict(base=name,revision=rev,thinking=a.thinking,task=task,dtype="bfloat16",threads=a.threads,adapter=adapter_meta,max_new=n,soft_deadline_seconds=a.max_seconds,load_seconds=load_seconds,rows=result,
        scope="greedy pure neural generation; shorter budgets scored from prefixes of the same run, not independent timings; only completed final numeric answer scored, no full derivation validation")
    if a.question is None:report["curve"]={str(b):dict(total=len(result),correct=sum(r["budget_scores"][str(b)]["relaxed"] for r in result),completed=sum(r["budget_scores"][str(b)]["completed"] for r in result)) for b in bounds}
    try:
        import resource
        report["peak_rss_kib_linux"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    except ImportError:report["peak_rss_kib_linux"]=None
    out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k!="rows"},ensure_ascii=False),flush=True)
if __name__=="__main__":main()
