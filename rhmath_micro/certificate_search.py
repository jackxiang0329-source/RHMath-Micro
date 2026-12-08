"""有界候选搜索：证书验证决定接受或拒绝，不读取参考答案。"""
from .certificate_score import score

def select_verified(row, generate, max_candidates=4, max_tokens=1024):
    if not 1<=max_candidates<=16 or not 1<=max_tokens<=8192:
        raise ValueError("invalid search budget")
    # 生成器和评分器只看到原数学问题，不传递参考证书与推导。
    problem={k:row[k] for k in ("topic","problem","question")}
    attempts=[]
    used=0
    for i in range(max_candidates):
        if used>=max_tokens: break
        result=generate(problem,i,max_tokens-used)
        n=result["tokens"]
        if type(n) is not int or not 0<n<=max_tokens-used:
            raise ValueError("candidate exceeded budget")
        used+=n
        text=result["text"]
        truncated=result.get("truncated",False)
        valid=score(text,problem,truncated)
        attempts.append(dict(index=i,tokens=n,valid=valid,truncated=truncated,text=text))
        if valid:
            return dict(status="verified_certificate",answer=text,attempts=attempts,used_tokens=used)
    return dict(status="unverified",answer=None,attempts=attempts,used_tokens=used)

def main():
    import argparse,json,time
    from pathlib import Path
    from .compare import BASES
    from .certificates import balanced
    from .train_certificates import prompt
    p=argparse.ArgumentParser()
    p.add_argument("--base",choices=BASES,required=True)
    p.add_argument("--adapter")
    p.add_argument("--candidates",type=int,default=4)
    p.add_argument("--tokens-per-candidate",type=int,default=256)
    p.add_argument("--dev-per-topic",type=int,default=1)
    p.add_argument("--threads",type=int,default=2)
    p.add_argument("--local-only",action="store_true")
    p.add_argument("--out",required=True)
    a=p.parse_args()
    if not (1<=a.candidates<=8 and 64<=a.tokens_per_candidate<=512 and 1<=a.dev_per_topic<=4 and 1<=a.threads<=8):
        p.error("invalid budget")
    import torch
    from transformers import AutoTokenizer,AutoModelForCausalLM
    torch.set_num_threads(a.threads)
    torch.manual_seed(42)
    name,rev,arch=BASES[a.base]
    kw=dict(revision=rev,trust_remote_code=False,local_files_only=a.local_only)
    tok=AutoTokenizer.from_pretrained(name,**kw)
    model=AutoModelForCausalLM.from_pretrained(name,torch_dtype=torch.float32,low_cpu_mem_usage=True,**kw)
    if model.config.model_type!=arch: raise RuntimeError("unexpected architecture")
    if a.adapter:
        from peft import PeftConfig,PeftModel
        adapter_cfg=PeftConfig.from_pretrained(a.adapter)
        if adapter_cfg.base_model_name_or_path!=name: raise ValueError("adapter base mismatch")
        model=PeftModel.from_pretrained(model,a.adapter)
    model.eval()
    for k in ("temperature","top_p","top_k"): setattr(model.generation_config,k,None)
    def generate(problem,i,remaining):
        ids=tok(prompt(tok,problem),return_tensors="pt",add_special_tokens=False).input_ids
        cap=min(remaining,a.tokens_per_candidate)
        options=dict(do_sample=False) if i==0 else dict(do_sample=True,temperature=0.7,top_p=0.9)
        with torch.no_grad():
            out=model.generate(ids,attention_mask=torch.ones_like(ids),max_new_tokens=cap,
                pad_token_id=tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id,**options)
        new=out[0,ids.shape[1]:]
        eos=model.generation_config.eos_token_id
        eos=[eos] if isinstance(eos,int) else (eos or [])
        return dict(text=tok.decode(new,skip_special_tokens=True),tokens=len(new),
            truncated=len(new)==cap and int(new[-1]) not in eos)
    rows=[]
    start=time.monotonic()
    for r in balanced("dev",a.dev_per_topic,20261210):
        result=select_verified(r,generate,a.candidates,a.candidates*a.tokens_per_candidate)
        rows.append(dict(topic=r["topic"],key=r["key"],**result))
    report=dict(base=name,revision=rev,config=vars(a),seed=42,total=len(rows),verified=sum(r["status"]=="verified_certificate" for r in rows),
        first_candidate_verified=sum(r["attempts"][0]["valid"] for r in rows),total_generated_tokens=sum(r["used_tokens"] for r in rows),
        seconds=time.monotonic()-start,rows=rows,scope="tool-verified candidate search; certificate only; dev not blind")
    path=Path(a.out);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=="__main__": main()
