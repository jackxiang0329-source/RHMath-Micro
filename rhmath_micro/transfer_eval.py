"""三底座迁移评测：不调用工具，不把答案传给模型。"""
import argparse,importlib.metadata,json,time
from pathlib import Path
from .distill_probe import MODELS
from .transfer_benchmark import dataset,check

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--base",choices=MODELS,required=True)
    p.add_argument("--per-topic",type=int,default=2)
    p.add_argument("--max-new",type=int,default=512)
    p.add_argument("--threads",type=int,default=2)
    p.add_argument("--out",required=True)
    p.add_argument("--local-only",action="store_true")
    a=p.parse_args()
    if not(1<=a.per_topic<=4 and 128<=a.max_new<=1024 and 1<=a.threads<=8):p.error("invalid budget")
    import torch
    from transformers import AutoTokenizer,AutoModelForCausalLM
    torch.set_num_threads(a.threads);torch.manual_seed(42)
    name,rev,arch=MODELS[a.base]
    kw=dict(revision=rev,trust_remote_code=False,local_files_only=a.local_only)
    tok=AutoTokenizer.from_pretrained(name,**kw)
    model=AutoModelForCausalLM.from_pretrained(name,torch_dtype=torch.float32,low_cpu_mem_usage=True,**kw)
    if model.config.model_type!=arch:raise RuntimeError("unexpected architecture")
    for k in ("temperature","top_p","top_k"):setattr(model.generation_config,k,None)
    model.eval();seen={};records=[]
    for row in dataset():
        topic=row["topic"];seen[topic]=seen.get(topic,0)+1
        if seen[topic]>a.per_topic:continue
        q=row["question"]+" 请给出必要的推导，最后一行仅写答案：及精确整数或分数。"
        opts=dict(tokenize=False,add_generation_prompt=True)
        if a.base!="r1":opts["enable_thinking"]=False
        prompt=tok.apply_chat_template([{"role":"user","content":q}],**opts)
        ids=tok(prompt,return_tensors="pt",add_special_tokens=False).input_ids
        start=time.monotonic()
        with torch.no_grad():
            out=model.generate(ids,attention_mask=torch.ones_like(ids),max_new_tokens=a.max_new,do_sample=False,pad_token_id=tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id)
        new=out[0,ids.shape[1]:]
        eos=model.generation_config.eos_token_id;eos=[eos] if isinstance(eos,int) else (eos or [])
        truncated=len(new)==a.max_new and int(new[-1]) not in eos
        response=tok.decode(new,skip_special_tokens=True)
        records.append(dict(id=row["id"],topic=topic,expected=row["expected"],response=response,truncated=truncated,
            tokens=len(new),seconds=time.monotonic()-start,correct=check(response,row["expected"],truncated)))
    per={}
    for r in records:
        x=per.setdefault(r["topic"],dict(total=0,correct=0,truncated=0))
        x["total"]+=1;x["correct"]+=int(r["correct"]);x["truncated"]+=int(r["truncated"])
    report=dict(base=name,revision=rev,config=vars(a),total=len(records),correct=sum(r["correct"] for r in records),
        truncated=sum(r["truncated"] for r in records),tokens=sum(r["tokens"] for r in records),seconds=sum(r["seconds"] for r in records),topics=per,
        versions={n:importlib.metadata.version(n) for n in ("torch","transformers")},rows=records,
        scope="public held-out transfer development set; exact final answer only, not proof quality or secret benchmark")
    try:
        import resource
        report["peak_rss_kib_linux"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    except ImportError:report["peak_rss_kib_linux"]=None
    path=Path(a.out);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k!="rows"},ensure_ascii=False,indent=2))
if __name__=="__main__":main()
