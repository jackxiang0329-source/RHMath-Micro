"""UGMathBench固定公开测试集的单数值三变体子集；非官方全量成绩。"""
import argparse,hashlib,json,time
from collections import Counter
from pathlib import Path
from .math_backbone_probe import MODELS,terminal,eval_score

REV="1c727eb25bc700cd1395db88ef0684fb801b54aa"
PINS={
 "Abstract_algebra":"fce887a710db5587dcb412a426e50a23c332381e30f2afd24f9f4f447e1938c1",
 "Calculus_-_multivariable":"26db27564a3c29b54e3fd812bb5424b60dc3e080297f3ec552c43c13e53a5648",
 "Complex_analysis":"6f12b2a1357198176c4ff241ec79682db50b6ba8dcc143fc4f3030a7bf6afcf6",
 "Differential_equations":"2f3ce51c1c7418bb42d40fe39c6dd392f8dde491b2a51bba73ce48d9c20759b9",
 "Linear_algebra":"9e3869a6a7fed6a621abb02839bdf21e549ea4ad68e1f98b91f0003f7ef38558",
 "Probability":"e2ef48fc7a3a8445419e06be777c5767ebe084c6992c8d89b83508e9289de01c",
}
def sha(b):return hashlib.sha256(b).hexdigest()

def variants(r):
    if not isinstance(r,dict):return None
    result=[]
    for v in (1,2,3):
        p=r.get(f"problem_v{v}");a=r.get(f"answer_v{v}");ty=r.get(f"answer_type_v{v}")
        if not isinstance(p,str) or not 30<=len(p)<=1600 or p.count("[ANS]")!=1 or not isinstance(a,list) or len(a)!=1 or ty!=["NV"]:return None
        val=a[0]
        if isinstance(val,int) and not isinstance(val,bool):val=str(val)
        if not isinstance(val,str) or len(val)>100:return None
        ans=terminal("Answer: "+val.strip())
        if ans is None:return None
        result.append(dict(version=v,question=p,answer=ans,question_sha256=sha(p.encode())))
    if len({x["question_sha256"] for x in result})!=3:return None
    return result

def select(folder):
    selected=[];counts={}
    for subject,pin in PINS.items():
        p=Path(folder)/(subject+".json")
        if p.stat().st_size>3_000_000:raise ValueError("data budget")
        raw=p.read_bytes()
        if sha(raw)!=pin:raise ValueError("source checksum mismatch "+subject)
        rows=json.loads(raw)
        if not isinstance(rows,list):raise ValueError("unexpected dataset shape")
        eligible=[]
        for i,r in enumerate(rows):
            v=variants(r)
            if v:
                k=sha(json.dumps([subject,*[x["question_sha256"] for x in v]],separators=(",",":")).encode())
                eligible.append(dict(subject=subject,index=i,key=k,variants=v))
        counts[subject]=dict(total=len(rows),eligible=len(eligible))
        if eligible:selected.append(min(eligible,key=lambda x:x["key"]))
    return selected,counts

def aggregate(rows):
    groups={}
    for r in rows:groups.setdefault(r["key"],[]).append(r)
    return dict(variants=len(rows),correct=sum(r["correct"] for r in rows),groups=len(groups),
        all_three_correct=sum(len(v)==3 and all(x["correct"] for x in v) for v in groups.values()),
        truncated=sum(r["truncated"] for r in rows),seconds=sum(r["seconds"] for r in rows),tokens=sum(r["tokens"] for r in rows))

def main():
    p=argparse.ArgumentParser();p.add_argument("--data",required=True);p.add_argument("--base",choices=MODELS,default="qwen");p.add_argument("--out",required=True);p.add_argument("--audit-only",action="store_true");a=p.parse_args()
    selected,counts=select(a.data)
    manifest=[dict(subject=r["subject"],index=r["index"],key=r["key"],question_sha256=[v["question_sha256"] for v in r["variants"]]) for r in selected]
    report=dict(source="UGMathBench/ugmathbench",revision=REV,license="GPL-3.0 dataset card",counts=counts,manifest=manifest,
        scope="restricted one-rational-placeholder English three-version public evaluation; not official full UGMathBench score; never train")
    print(json.dumps(report,ensure_ascii=False),flush=True)
    if not a.audit_only:
        if len(selected)<4:raise RuntimeError("not enough subjects for comparison")
        import torch
        from transformers import AutoModelForCausalLM,AutoTokenizer
        torch.set_num_threads(2);torch.manual_seed(42)
        name,rev,arch=MODELS[a.base];kw=dict(revision=rev,trust_remote_code=False)
        tok=AutoTokenizer.from_pretrained(name,**kw)
        model=AutoModelForCausalLM.from_pretrained(name,torch_dtype=torch.bfloat16,low_cpu_mem_usage=True,**kw)
        if model.config.model_type!=arch:raise RuntimeError("architecture")
        for k in ("temperature","top_p","top_k"):setattr(model.generation_config,k,None)
        model.eval();rows=[]
        for r in selected:
            for v in r["variants"]:
                prompt=tok.apply_chat_template([{"role":"user","content":v["question"]+"\nFill the single [ANS] with an exact integer or fraction. Reason independently without tools. End with a line 'Answer: ' followed by the exact number."}],tokenize=False,add_generation_prompt=True,enable_thinking=False)
                ids=tok(prompt,return_tensors="pt",add_special_tokens=False).input_ids;t=time.monotonic()
                with torch.no_grad():
                    seq=model.generate(ids,attention_mask=torch.ones_like(ids),max_new_tokens=256,do_sample=False,pad_token_id=tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id)
                gen=seq[0,ids.shape[1]:];eos=model.generation_config.eos_token_id;eos=[eos] if isinstance(eos,int) else (eos or [])
                cut=len(gen)==256 and int(gen[-1]) not in eos
                text=tok.decode(gen,skip_special_tokens=True);sc=eval_score(text,v["answer"],cut)
                # 不在公开产物中复制数据题文、参考答案或生成原文。
                row=dict(key=r["key"],subject=r["subject"],index=r["index"],version=v["version"],correct=sc["relaxed"],truncated=cut,tokens=len(gen),seconds=time.monotonic()-t,response_sha256=sha(text.encode()))
                rows.append(row);print(json.dumps(row,ensure_ascii=False),flush=True)
        report.update(base=name,model_revision=rev,dtype="bfloat16",metrics=aggregate(rows),rows=rows)
        try:
            import resource
            report["peak_rss_kib_linux"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        except ImportError:report["peak_rss_kib_linux"]=None
    out=Path(a.out);out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k not in ("rows","manifest")},ensure_ascii=False),flush=True)
if __name__=="__main__":main()
