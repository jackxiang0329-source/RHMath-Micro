"""真实开放权重底座对照及教师采样。训练/开发严格分开。"""
import argparse,hashlib,importlib.metadata,json,time
from pathlib import Path
from .compare import BASES
from .certificates import balanced
from .graph_certificates import balanced as graph_data
from .preference import SCHEMAS,assess
from .teacher_intake import training_registry,admit

MODELS={**BASES,"r1":("deepseek-ai/DeepSeek-R1-Distill-Qwen-1.5B","5d855994a14ece09d6ab1f392b84426484b99da4","qwen2")}
LICENSES={"qwen":"Apache-2.0","minicpm":"Apache-2.0","r1":"MIT"}

def text_prompt(tok,row,base):
    q=row["question"]+" 请先作必要的数学计算，最后一行输出合法 JSON 证书，格式为 证书："+SCHEMAS[row["topic"]]+"，用实际整数替换占位符。"
    kw=dict(tokenize=False,add_generation_prompt=True)
    # R1 已蒸馏推理底座不假设支持 Qwen3 的思考开关。
    if base!="r1": kw["enable_thinking"]=False
    return tok.apply_chat_template([{"role":"user","content":q}],**kw)

def generate(model,tok,row,base,max_new):
    import torch
    ids=tok(text_prompt(tok,row,base),return_tensors="pt",add_special_tokens=False).input_ids
    start=time.monotonic()
    with torch.no_grad():
        out=model.generate(ids,attention_mask=torch.ones_like(ids),max_new_tokens=max_new,do_sample=False,
            pad_token_id=tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id)
    tokens=out[0,ids.shape[1]:]
    eos=model.generation_config.eos_token_id
    eos=[eos] if isinstance(eos,int) else (eos or [])
    truncated=len(tokens)==max_new and int(tokens[-1]) not in eos
    output=tok.decode(tokens,skip_special_tokens=True)
    return dict(key=row["key"],topic=row["topic"],output=output,truncated=truncated,
        tokens=len(tokens),seconds=time.monotonic()-start,valid=assess(row,output,truncated))

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--base",choices=MODELS,required=True)
    p.add_argument("--dev-per-topic",type=int,default=1)
    p.add_argument("--teacher-per-topic",type=int,default=0)
    p.add_argument("--max-new",type=int,default=512)
    p.add_argument("--threads",type=int,default=2)
    p.add_argument("--local-only",action="store_true")
    p.add_argument("--out",required=True)
    a=p.parse_args()
    if not(1<=a.dev_per_topic<=4 and 0<=a.teacher_per_topic<=4 and 128<=a.max_new<=768 and 1<=a.threads<=8): p.error("unsupported probe budget")
    import torch
    from transformers import AutoTokenizer,AutoModelForCausalLM
    torch.set_num_threads(a.threads);torch.manual_seed(42)
    name,rev,arch=MODELS[a.base]
    kw=dict(revision=rev,trust_remote_code=False,local_files_only=a.local_only)
    tok=AutoTokenizer.from_pretrained(name,**kw)
    model=AutoModelForCausalLM.from_pretrained(name,torch_dtype=torch.float32,low_cpu_mem_usage=True,**kw)
    if model.config.model_type!=arch: raise RuntimeError("model architecture mismatch")
    for k in ("temperature","top_p","top_k"): setattr(model.generation_config,k,None)
    model.eval()
    dev=balanced("dev",a.dev_per_topic,20261214)+graph_data("dev",a.dev_per_topic,20261214)
    dev_records=[generate(model,tok,r,a.base,a.max_new) for r in dev]
    out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    report=dict(base=name,revision=rev,license=LICENSES[a.base],args=vars(a),parameters=sum(x.numel() for x in model.parameters()),
        versions={n:importlib.metadata.version(n) for n in ("torch","transformers","huggingface-hub")},
        dev_total=len(dev_records),dev_valid=sum(x["valid"] for x in dev_records),dev_truncated=sum(x["truncated"] for x in dev_records),
        dev_tokens=sum(x["tokens"] for x in dev_records),dev_seconds=sum(x["seconds"] for x in dev_records),dev_rows=dev_records,
        scope="unadapted greedy baseline, six structured topics; not olympiad benchmark or best achievable accuracy")
    if a.teacher_per_topic:
        registry=training_registry(a.teacher_per_topic,42)
        if set(registry)&{r["key"] for r in dev}: raise RuntimeError("leakage")
        raw=[]
        for r in registry.values():
            generated=generate(model,tok,r,a.base,a.max_new)
            raw.append(dict(generated,teacher=name,revision=rev,license=LICENSES[a.base]))
        accepted,intake=admit(raw,registry)
        for filename,data in (("teacher-raw.jsonl",raw),("teacher-accepted.jsonl",accepted)):
            payload="".join(json.dumps(r,ensure_ascii=False,sort_keys=True)+"\n" for r in data).encode()
            (out/filename).write_bytes(payload)
            intake[filename+"_sha256"]=hashlib.sha256(payload).hexdigest()
        intake["teacher_total"]=len(raw)
        intake["teacher_tokens"]=sum(r["tokens"] for r in raw)
        intake["teacher_seconds"]=sum(r["seconds"] for r in raw)
        intake["accepted_topics"]=sorted({r["topic"] for r in accepted})
        intake["eligible_for_pilot_student_sft"]=len(accepted)>=6 and len(intake["accepted_topics"])>=4
        report["teacher_intake"]=intake
    try:
        import resource
        report["peak_rss_kib_linux"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    except ImportError: report["peak_rss_kib_linux"]=None
    (out/"metrics.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k!="dev_rows"},ensure_ascii=False,indent=2))
if __name__=="__main__": main()
