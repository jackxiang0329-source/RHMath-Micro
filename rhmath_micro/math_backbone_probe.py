"""同预算纯模型底座比较；精确末尾答案，另外记录格式错误。"""
import argparse,hashlib,json,re,time
from fractions import Fraction
from pathlib import Path
from .compare import BASES
from .reasoning_curriculum import generate,TOPICS
from .reasoning_adapt import score

MODELS=dict(BASES,math=("Qwen/Qwen2.5-Math-1.5B-Instruct","ed26cc9ed72a89baf46a5fa98a1fdba10862ba75","qwen2"))
NUM=r"[+-]?\d{1,80}"
RATIONAL=NUM+r"(?:/\d{1,80})?"
TEXFRAC=r"([+-]?)\\(?:dfrac|tfrac|frac)\{("+NUM+r")\}\{(\d{1,80})\}"
def terminal(text):
    s=text.strip().replace("−","-")
    # 只解析完整末尾标记；不从中间运算或任意数字中猜答案。
    s=re.sub(r"[\s。！.!]+$","",s)
    s=re.sub(r"(?:\\\]|\$\$|\\\)|\$)$","",s).strip()
    m=re.search(r"(?:\\boxed\{("+RATIONAL+r")\}|\\boxed\{("+TEXFRAC+r")\}|(?:^|\n)(?:答案|Answer)[：:]\s*\$?("+RATIONAL+r"|"+TEXFRAC+r")\}?)$",s,re.I)
    if not m:return None
    # 从唯一已匹配的末尾标记重新解析，避免捕获组位置耦合。
    t=m[0].strip()
    if t.startswith(r"\boxed{"):t=t[len(r"\boxed{"):-1]
    else:t=re.sub(r"^(?:答案|Answer)[：:]\s*\$?","",t,flags=re.I)
    fm=re.fullmatch(TEXFRAC,t)
    try:
        if fm:return str(Fraction(int(fm[2]),int(fm[3]))*(-1 if fm[1]=="-" else 1))
        if re.fullmatch(RATIONAL,t):return str(Fraction(t))
    except (ValueError,ZeroDivisionError):pass
    return None

def eval_score(text,expected,truncated):
    exact=score(text,expected,truncated)
    value=terminal(text)
    return dict(strict=exact["correct"],relaxed=not truncated and value is not None and Fraction(value)==Fraction(expected),
                parsed=value,format_ok=exact["format_ok"],truncated=truncated)

def sample():
    rows=generate("dev",2,20261208)
    return [next(r for r in rows if r["topic"]==topic) for topic in TOPICS]

def main():
    p=argparse.ArgumentParser();p.add_argument("--base",choices=MODELS,required=True);p.add_argument("--out",required=True);a=p.parse_args()
    import torch
    from transformers import AutoTokenizer,AutoModelForCausalLM
    torch.set_num_threads(2);torch.manual_seed(42)
    name,rev,arch=MODELS[a.base];kw=dict(revision=rev,trust_remote_code=False)
    t=time.monotonic();tok=AutoTokenizer.from_pretrained(name,**kw)
    model=AutoModelForCausalLM.from_pretrained(name,torch_dtype=torch.bfloat16,low_cpu_mem_usage=True,**kw)
    if model.config.model_type!=arch:raise RuntimeError("unexpected architecture")
    load_seconds=time.monotonic()-t
    for k in ("temperature","top_p","top_k"):setattr(model.generation_config,k,None)
    model.eval();out=[];rows=sample()
    for r in rows:
        msg=r["question"]+" 请独立推导，不调用工具，最后一行只写答案：及精确整数或分数。"
        prompt=tok.apply_chat_template([{"role":"user","content":msg}],tokenize=False,add_generation_prompt=True,enable_thinking=False)
        ids=tok(prompt,return_tensors="pt",add_special_tokens=False).input_ids
        t=time.monotonic()
        with torch.no_grad():
            seq=model.generate(ids,attention_mask=torch.ones_like(ids),max_new_tokens=256,do_sample=False,pad_token_id=tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id)
        gen=seq[0,ids.shape[1]:];eos=model.generation_config.eos_token_id;eos=[eos] if isinstance(eos,int) else (eos or [])
        truncated=len(gen)==256 and int(gen[-1]) not in eos
        text=tok.decode(gen,skip_special_tokens=True)
        rec=dict(key=r["key"],topic=r["topic"],expected=r["answer"],response=text,tokens=len(gen),seconds=time.monotonic()-t,**eval_score(text,r["answer"],truncated))
        out.append(rec);print(json.dumps({k:v for k,v in rec.items() if k!="response"},ensure_ascii=False),flush=True)
    report=dict(base=name,revision=rev,dtype="bfloat16",parameters=sum(p.numel() for p in model.parameters()),load_seconds=load_seconds,
      total=len(out),strict=sum(r["strict"] for r in out),relaxed=sum(r["relaxed"] for r in out),truncated=sum(r["truncated"] for r in out),
      tokens=sum(r["tokens"] for r in out),seconds=sum(r["seconds"] for r in out),rows=out,
      sample_sha256=hashlib.sha256(json.dumps(rows,ensure_ascii=False,sort_keys=True).encode()).hexdigest(),
      scope="same eight public parametric transfer cases; BF16 CPU, fixed prompt/256-token budget; no tools; final rational answer, not whole proof")
    try:
        import resource
        report["peak_rss_kib_linux"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    except ImportError:report["peak_rss_kib_linux"]=None
    path=Path(a.out);path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k!="rows"},ensure_ascii=False),flush=True)
if __name__=="__main__":main()
