"""轻量模型只做可信证明策略排序，不执行模型生成的 Lean 源码。"""
import argparse
import json
import math
from pathlib import Path
import time
from .proof_search import TASKS,STRATEGIES,DEFAULT_ORDER,search
from .compare import BASES

def rank(scores):
    if set(scores)!=set(STRATEGIES) or any(not math.isfinite(v) for v in scores.values()):
        raise ValueError("invalid strategy scores")
    # 同分用固定原顺序，保证可复现。
    return sorted(DEFAULT_ORDER,key=lambda s:(-scores[s],DEFAULT_ORDER.index(s)))

def compare_policy(task,scores,budget,checker=None):
    kw={} if checker is None else {"checker":checker}
    baseline=search(task,DEFAULT_ORDER,budget,**kw)
    ranked=search(task,rank(scores),budget,**kw)
    return dict(task=task,scores=scores,baseline=baseline,ranked=ranked)

def prompt(tokenizer,task):
    title,goal=TASKS[task]
    candidates="\n".join(f"{sid}: {STRATEGIES[sid]}" for sid in DEFAULT_ORDER)
    q=f"选择能证明下列 Lean 4 定理的策略 ID。只输出一个 ID，不输出证明代码。\n目标：{goal}\n候选：\n{candidates}"
    return tokenizer.apply_chat_template([{"role":"user","content":q}],tokenize=False,add_generation_prompt=True,enable_thinking=False)

def score_strategies(model,tok,task):
    import torch
    prefix=tok.encode(prompt(tok,task),add_special_tokens=False)
    scores={}
    token_cost=0
    with torch.no_grad():
        for sid in DEFAULT_ORDER:
            suffix=tok.encode(sid,add_special_tokens=False)+[tok.eos_token_id]
            if not prefix or not suffix or len(prefix)+len(suffix)>768: raise RuntimeError("invalid context")
            ids=torch.tensor([prefix+suffix])
            logits=model(input_ids=ids,use_cache=False).logits[0,len(prefix)-1:-1].float()
            targets=ids[0,len(prefix):]
            lp=(logits.gather(1,targets[:,None]).squeeze(1)-torch.logsumexp(logits,dim=-1)).mean()
            scores[sid]=float(lp);token_cost+=ids.numel()
    return scores,token_cost

def summarize(rows):
    return {k:dict(verified=sum(r[k]["status"]=="kernel_verified" for r in rows),
        attempts=sum(len(r[k]["attempts"]) for r in rows),
        kernel_seconds=sum(a["seconds"] for r in rows for a in r[k]["attempts"])) for k in ("baseline","ranked")}

def main():
    p=argparse.ArgumentParser();p.add_argument("--base",choices=BASES,default="qwen")
    p.add_argument("--budget",type=int,default=3);p.add_argument("--threads",type=int,default=2)
    p.add_argument("--out",default="artifacts/proof-policy.json");p.add_argument("--local-only",action="store_true")
    a=p.parse_args()
    if not 1<=a.budget<=10 or not 1<=a.threads<=8:p.error("invalid budget")
    import torch
    from transformers import AutoTokenizer,AutoModelForCausalLM
    torch.set_num_threads(a.threads);torch.manual_seed(42)
    name,rev,arch=BASES[a.base]
    kw=dict(revision=rev,trust_remote_code=False,local_files_only=a.local_only)
    tok=AutoTokenizer.from_pretrained(name,**kw)
    model=AutoModelForCausalLM.from_pretrained(name,torch_dtype=torch.float32,low_cpu_mem_usage=True,**kw)
    if model.config.model_type!=arch:raise RuntimeError("unexpected architecture")
    model.eval()
    records=[];tokens=0;ranking_seconds=0
    for task in TASKS:
        start=time.monotonic();scores,cost=score_strategies(model,tok,task)
        ranking_seconds+=time.monotonic()-start;tokens+=cost
        records.append(compare_policy(task,scores,a.budget))
    report=dict(base=name,revision=rev,total=len(records),budget=a.budget,ranking_seconds=ranking_seconds,
        ranking_input_tokens=tokens,results=summarize(records),rows=records,
        scope="model ranks fixed proof strategies, kernel checks trusted goals; not autonomous proof generation")
    try:
        import resource
        report["peak_rss_kib_linux"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    except ImportError:report["peak_rss_kib_linux"]=None
    path=Path(a.out);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k!="rows"},ensure_ascii=False))
if __name__=="__main__":main()
