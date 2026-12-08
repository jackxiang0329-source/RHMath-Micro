"""一次前向计算的固定策略排序。模型不生成或修改 Lean 源码。"""
import argparse
import json
from pathlib import Path
import time
from .compare import BASES
from .proof_search import TASKS,STRATEGIES,DEFAULT_ORDER
from .proof_policy import compare_policy,summarize

LETTERS=tuple("ABCDEFGHIJ")

def mapping(tok,order=DEFAULT_ORDER):
    if len(order)!=len(LETTERS) or set(order)!=set(DEFAULT_ORDER):
        raise ValueError("invalid strategy order")
    ids=[]
    for label in LETTERS:
        encoded=tok.encode(label,add_special_tokens=False)
        if len(encoded)!=1:raise ValueError("label must be exactly one token")
        ids.append(encoded[0])
    if len(set(ids))!=len(ids):raise ValueError("duplicate label tokens")
    return dict(zip(order,zip(LETTERS,ids)))

def rank_logits(logits,labels):
    """只使用十个合法标签对应的 logits，不把它们当成校准成功概率。"""
    import torch
    ids=[labels[s][1] for s in DEFAULT_ORDER]
    if logits.ndim!=1 or min(ids)<0 or max(ids)>=logits.numel():raise ValueError("invalid logits")
    selected=logits[ids].float()
    if not torch.isfinite(selected).all():raise ValueError("non-finite scores")
    return dict(zip(DEFAULT_ORDER,selected.tolist()))

def make_prompt(tok,task,labels):
    options="\n".join(f"{label}: {STRATEGIES[s]}" for s,(label,_) in labels.items())
    q=f"从 A 到 J 选择最可能完成下列 Lean 4 证明的策略。只输出一个大写英文字母。\n定理：{TASKS[task][1]}\n候选：\n{options}"
    return tok.apply_chat_template([{"role":"user","content":q}],tokenize=False,add_generation_prompt=True,enable_thinking=False)

def score(model,tok,task,reverse=False):
    import torch
    order=tuple(reversed(DEFAULT_ORDER)) if reverse else DEFAULT_ORDER
    labels=mapping(tok,order)
    prompt=make_prompt(tok,task,labels)
    ids=tok.encode(prompt,add_special_tokens=False)
    if not 1<=len(ids)<=768:raise ValueError("prompt out of budget")
    # 验证候选字母的 tokenization 与实际提示连接边界一致，
    # 否则不能用其 next-token logit 代替候选评分。
    for s,(label,token_id) in labels.items():
        if tok.encode(prompt+label,add_special_tokens=False)!=ids+[token_id]:
            raise ValueError(f"label boundary mismatch: {label}")
    with torch.no_grad():
        output=model(input_ids=torch.tensor([ids]),use_cache=False)
        values=rank_logits(output.logits[0,-1],labels)
    return values,len(ids)

def main():
    p=argparse.ArgumentParser();p.add_argument("--base",choices=BASES,default="qwen")
    p.add_argument("--budget",type=int,default=3);p.add_argument("--threads",type=int,default=2)
    p.add_argument("--out",default="artifacts/fast-proof-policy.json")
    p.add_argument("--local-only",action="store_true");a=p.parse_args()
    if not 1<=a.budget<=10 or not 1<=a.threads<=8:p.error("invalid budget")
    import torch
    from transformers import AutoTokenizer,AutoModelForCausalLM
    torch.set_num_threads(a.threads);torch.manual_seed(42)
    name,rev,arch=BASES[a.base]
    kw=dict(revision=rev,trust_remote_code=False,local_files_only=a.local_only)
    tok=AutoTokenizer.from_pretrained(name,**kw)
    model=AutoModelForCausalLM.from_pretrained(name,torch_dtype=torch.float32,low_cpu_mem_usage=True,**kw)
    if model.config.model_type!=arch:raise RuntimeError("unexpected architecture")
    model.eval();rows=[];seconds=0;tokens=0
    for task in TASKS:
        start=time.monotonic()
        normal,n=score(model,tok,task);reverse,m=score(model,tok,task,True)
        seconds+=time.monotonic()-start;tokens+=n+m
        # 两次排序抵消部分选项位置偏差；不同排列原始 logit 有整体偏移，
        # 用各自去均值后再平均。
        a0=sum(normal.values())/len(normal);b0=sum(reverse.values())/len(reverse)
        combined={s:((normal[s]-a0)+(reverse[s]-b0))/2 for s in DEFAULT_ORDER}
        result=compare_policy(task,combined,a.budget)
        result["normal_scores"]=normal;result["reverse_scores"]=reverse;rows.append(result)
    report=dict(base=name,revision=rev,budget=a.budget,total=len(rows),ranking_seconds=seconds,
        ranking_input_tokens=tokens,forward_calls=2*len(rows),results=summarize(rows),rows=rows,
        scope="two single-forward label rankings per trusted goal; no free-form generation or proof synthesis")
    try:
        import resource
        report["peak_rss_kib_linux"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    except ImportError:report["peak_rss_kib_linux"]=None
    out=Path(a.out);out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k!="rows"},ensure_ascii=False))
if __name__=="__main__":main()
