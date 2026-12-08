"""学生蒸馏训练：从真实教师原始记录重新核验，不信任已有准入文件。"""
import argparse,hashlib,importlib.metadata,json,time
from pathlib import Path
from .compare import BASES
from .teacher_intake import training_registry,admit
from .distill_probe import text_prompt,generate
from .certificates import balanced
from .graph_certificates import balanced as graph_data

def prepare(raw_path,per_topic,seed=42):
    path=Path(raw_path)
    if path.stat().st_size>20_000_000: raise ValueError("teacher input too large")
    raw=path.read_bytes()
    records=[json.loads(line) for line in raw.decode("utf-8").splitlines() if line.strip()]
    accepted,report=admit(records,training_registry(per_topic,seed))
    report["raw_sha256"]=hashlib.sha256(raw).hexdigest()
    report["topics"]=sorted({r["topic"] for r in accepted})
    report["eligible"]=len(accepted)>=6 and len(report["topics"])>=4
    return accepted,report

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--base",choices=BASES,required=True)
    p.add_argument("--teacher-raw",required=True)
    p.add_argument("--registry-per-topic",type=int,default=1)
    p.add_argument("--rights-reviewed",action="store_true",help="确认已审查实际教师及输出训练权利")
    p.add_argument("--max-steps",type=int,default=24)
    p.add_argument("--threads",type=int,default=2)
    p.add_argument("--max-context",type=int,default=768)
    p.add_argument("--max-new",type=int,default=512)
    p.add_argument("--local-only",action="store_true")
    p.add_argument("--out",required=True)
    a=p.parse_args()
    if not (1<=a.registry_per_topic<=1000 and 6<=a.max_steps<=100 and 1<=a.threads<=8 and 256<=a.max_context<=1024 and 128<=a.max_new<=768):
        p.error("invalid resource budget")
    accepted,quality=prepare(a.teacher_raw,a.registry_per_topic)
    out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    quality["rights_review_confirmed"]=a.rights_reviewed
    if not quality["eligible"] or not a.rights_reviewed:
        report=dict(status="skipped_quality_or_rights_gate",quality=quality)
        (out/"metrics.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
        print(json.dumps(report,ensure_ascii=False));return
    import random,torch
    from transformers import AutoTokenizer,AutoModelForCausalLM
    from peft import LoraConfig,get_peft_model,PeftModel
    torch.set_num_threads(a.threads);torch.manual_seed(42)
    name,rev,arch=BASES[a.base]
    kw=dict(revision=rev,trust_remote_code=False,local_files_only=a.local_only)
    tok=AutoTokenizer.from_pretrained(name,**kw)
    model=AutoModelForCausalLM.from_pretrained(name,torch_dtype=torch.float32,low_cpu_mem_usage=True,**kw)
    if model.config.model_type!=arch: raise RuntimeError("unexpected architecture")
    for k in ("temperature","top_p","top_k"): setattr(model.generation_config,k,None)
    registry=training_registry(a.registry_per_topic,42)
    random.Random(42).shuffle(accepted)
    selected=accepted[:a.max_steps]
    dev=balanced("dev",1,20261215)+graph_data("dev",1,20261215)
    if set(registry)&{r["key"] for r in dev}: raise RuntimeError("leakage")
    encoded=[]
    for r in selected:
        row=registry[r["key"]]
        prefix=tok.encode(text_prompt(tok,row,a.base),add_special_tokens=False)
        suffix=tok.encode(r["completion"],add_special_tokens=False)+[tok.eos_token_id]
        if len(prefix)+len(suffix)>a.max_context: raise RuntimeError("training example exceeds context")
        encoded.append((torch.tensor([prefix+suffix]),torch.tensor([[-100]*len(prefix)+suffix])))
    def evaluate(m):
        m.eval()
        rows=[generate(m,tok,r,a.base,a.max_new) for r in dev]
        return dict(total=len(rows),valid=sum(r["valid"] for r in rows),truncated=sum(r["truncated"] for r in rows),rows=rows)
    before=evaluate(model)
    model=get_peft_model(model,LoraConfig(task_type="CAUSAL_LM",r=8,lora_alpha=16,lora_dropout=0,target_modules=["q_proj","v_proj"]))
    params=[v for v in model.parameters() if v.requires_grad]
    opt=torch.optim.AdamW(params,lr=2e-5);losses=[];start=time.monotonic();model.train()
    for ids,labels in encoded:
        opt.zero_grad(set_to_none=True)
        loss=model(input_ids=ids,labels=labels,use_cache=False).loss
        if not torch.isfinite(loss): raise RuntimeError("nonfinite loss")
        loss.backward();torch.nn.utils.clip_grad_norm_(params,1.0);opt.step()
        losses.append(float(loss.detach()))
    elapsed=time.monotonic()-start
    after=evaluate(model)
    adapter=out/"adapter";model.save_pretrained(adapter,safe_serialization=True);tok.save_pretrained(adapter)
    restored=PeftModel.from_pretrained(model.unload(),adapter)
    reload=evaluate(restored)
    def stable(r):
        return [{k:v for k,v in row.items() if k!="seconds"} for row in r["rows"]]
    if stable(after)!=stable(reload): raise RuntimeError("reload mismatch")
    w=adapter/"adapter_model.safetensors"
    report=dict(status="trained",base=name,revision=rev,quality=quality,config=vars(a),
        train_keys=[r["key"] for r in selected],dev_keys=[r["key"] for r in dev],
        trainable=sum(v.numel() for v in params),losses=losses,training_seconds=elapsed,baseline=before,adapted=after,
        reload_matches=True,adapter_bytes=w.stat().st_size,adapter_sha256=hashlib.sha256(w.read_bytes()).hexdigest(),
        versions={n:importlib.metadata.version(n) for n in ("torch","transformers","peft")},
        scope="small pilot verified certificate distillation; not olympiad ability or full teacher reasoning")
    try:
        import resource
        report["peak_rss_kib_linux"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    except ImportError: report["peak_rss_kib_linux"]=None
    (out/"metrics.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=="__main__": main()
