"""纯模型长推理预算与实测；不改写位置编码，不注入参考答案。"""
import argparse,json,time,hashlib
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

def make_prompt(tok,question,base,thinking):
    if thinking=="on" and base!="qwen":raise ValueError("explicit thinking switch only validated for Qwen")
    kw={} if thinking=="native" else {"enable_thinking":thinking=="on"}
    return tok.apply_chat_template([{"role":"user","content":question+"\n请独立完成数学推导并检查结果，不使用外部工具。最后一行写答案：及精确整数或分数。"}],tokenize=False,add_generation_prompt=True,**kw)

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
    p.add_argument("--out",required=True)
    a=p.parse_args();n=a.max_new if a.max_new is not None else MODES[a.mode]
    if not 1<=n<=65536:p.error("max-new must be 1..65536")
    if n>=CONTEXT[a.base]:p.error("output alone exceeds or fills supported context; reserve prompt space")
    if a.question is not None and not 1<=len(a.question)<=200000:p.error("question length")
    import torch
    from transformers import AutoTokenizer,AutoConfig,AutoModelForCausalLM
    torch.set_num_threads(2);torch.manual_seed(42)
    name,rev,arch=MODELS[a.base];kw=dict(revision=rev,trust_remote_code=False,local_files_only=not a.allow_download)
    cfg=AutoConfig.from_pretrained(name,**kw);tok=AutoTokenizer.from_pretrained(name,**kw)
    if cfg.model_type!=arch:raise ValueError("architecture mismatch")
    rows=sample_rows() if a.question is None else [dict(key="user",topic="user",question=a.question)]
    inputs=[]
    for r in rows:
        ids=tok(make_prompt(tok,r["question"],a.base,a.thinking),return_tensors="pt",add_special_tokens=False).input_ids
        b=budget(a.base,cfg,ids.shape[1],n,a.kv_gib)
        inputs.append((r,ids,b))
    out=Path(a.out);out.parent.mkdir(parents=True,exist_ok=True)
    t=time.monotonic();model=AutoModelForCausalLM.from_pretrained(name,torch_dtype=torch.bfloat16,low_cpu_mem_usage=True,**kw);model.eval()
    load_seconds=time.monotonic()-t
    for k in ("temperature","top_p","top_k"):setattr(model.generation_config,k,None)
    eos=model.generation_config.eos_token_id;eos={eos} if isinstance(eos,int) else set(eos or [])
    if not eos:raise ValueError("missing stop token")
    bounds=sorted({b for b in (256,512,1024,2048,4096,8192,16384,32768,65536,n) if b<=n})
    result=[]
    for r,ids,b in inputs:
        t=time.monotonic()
        with torch.no_grad():
            seq=model.generate(ids,attention_mask=torch.ones_like(ids),max_new_tokens=n,do_sample=False,use_cache=True,pad_token_id=tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id)
        tokens=seq[0,ids.shape[1]:].tolist();seconds=time.monotonic()-t
        text=tok.decode(tokens,skip_special_tokens=True)
        row=dict(key=r["key"],topic=r["topic"],budget=b,generated=len(tokens),completed=bool(tokens and tokens[-1] in eos),seconds=seconds,response=text)
        if "answer" in r:row["budget_scores"]=score_budgets(tokens,tok,eos,r["answer"],bounds)
        result.append(row)
        print(json.dumps({k:v for k,v in row.items() if k!="response"},ensure_ascii=False),flush=True)
    report=dict(base=name,revision=rev,thinking=a.thinking,dtype="bfloat16",max_new=n,load_seconds=load_seconds,rows=result,
        scope="greedy pure neural generation; shorter budgets scored from prefixes of the same run, not independent timings; only completed final numeric answer scored, no full derivation validation")
    if a.question is None:report["curve"]={str(b):dict(total=len(result),correct=sum(r["budget_scores"][str(b)]["relaxed"] for r in result),completed=sum(r["budget_scores"][str(b)]["completed"] for r in result)) for b in bounds}
    try:
        import resource
        report["peak_rss_kib_linux"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    except ImportError:report["peak_rss_kib_linux"]=None
    out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k!="rows"},ensure_ascii=False),flush=True)
if __name__=="__main__":main()
