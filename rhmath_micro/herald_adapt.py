"""冻结、内核验证的Herald证明专项SFT；仅生成受限策略，离线内核评分。"""
import argparse,hashlib,json,random,tempfile,time
from pathlib import Path
from collections import Counter
from .herald_verified import lean_source,verify
from .compare import BASES

SOURCE_RUN=48019597385
SOURCE_ARTIFACT=16148084703
SOURCE_DIGEST="sha256:a416096659ad481b2e47806692652e4e995d90eb34b1163490e72716008f84ee"
def digest(raw):return hashlib.sha256(raw).hexdigest()

def load(folder):
    folder=Path(folder)
    report=json.loads((folder/"admission.json").read_text(encoding="utf-8"))
    if report.get("eligible") is not True or report.get("verified")!={"train":46,"dev":19}:raise ValueError("unexpected frozen admission")
    groups={}
    for part,n in (("train",46),("dev",19)):
        p=folder/(part+".jsonl")
        if p.stat().st_size>500_000:raise ValueError("artifact budget")
        rows=[json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
        if len(rows)!=n:raise ValueError("count mismatch")
        for r in rows:
            check=r["kernel_check"]
            if r["partition"]!=part or check.get("status")!="verified" or check.get("returncode")!=0 or check.get("code_sha256")!=digest(lean_source(r,r["proof"]).encode()):raise ValueError("verification record mismatch")
        groups[part]=rows
    a,b=groups["train"],groups["dev"]
    for k in ("id","statement_sha256","module_group"):
        if {r[k] for r in a}&{r[k] for r in b}:raise ValueError("train/dev overlap "+k)
    if len({r["topic"] for r in a})!=7:raise ValueError("coverage mismatch")
    return a,b

def prompt(tok,r):
    msg="Complete the Lean 4 theorem below. Output exactly one short tactic, not a theorem declaration or explanation. Do not use sorry, admit or the original theorem name.\n"+r["header"]+"\n"+"theorem goal "+r["goal"]+" := by"
    return tok.apply_chat_template([{"role":"user","content":msg}],tokenize=False,add_generation_prompt=True,enable_thinking=False)

def evaluate(model,tok,dev,cwd):
    import torch
    model.eval();generated=[]
    for r in dev:
        ids=tok(prompt(tok,r),return_tensors="pt",add_special_tokens=False).input_ids
        if ids.shape[1]>672:
            generated.append((r,"",False,0,0.0,"context_limit"));continue
        t=time.monotonic()
        with torch.no_grad():
            seq=model.generate(ids,attention_mask=torch.ones_like(ids),max_new_tokens=96,do_sample=False,pad_token_id=tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id)
        gen=seq[0,ids.shape[1]:];eos=model.generation_config.eos_token_id;eos=[eos] if isinstance(eos,int) else (eos or [])
        cut=len(gen)==96 and int(gen[-1]) not in eos
        raw=tok.decode(gen,skip_special_tokens=True)
        generated.append((r,raw,cut,len(gen),time.monotonic()-t,None))
    # 所有模型生成先结束，之后才进行Lean核验；不把验证反馈给生成。
    result=[]
    with tempfile.TemporaryDirectory(prefix="rhmath-herald-eval-") as d:
        path=Path(d)/"Goal.lean"
        for r,raw,cut,n,seconds,reason in generated:
            proof=raw.strip()
            check=dict(status=reason or "truncated",seconds=0.0) if reason or cut else verify(r,proof,cwd,path)
            result.append(dict(id=r["id"],topic=r["topic"],response=raw,exact=not cut and not reason and proof==r["proof"],
              status=check["status"],tokens=n,generation_seconds=seconds,verification_seconds=check["seconds"],truncated=cut))
    return dict(total=len(result),verified=sum(r["status"]=="verified" for r in result),exact=sum(r["exact"] for r in result),
       status_counts=dict(Counter(r["status"] for r in result)),generation_seconds=sum(r["generation_seconds"] for r in result),
       verification_seconds=sum(r["verification_seconds"] for r in result),tokens=sum(r["tokens"] for r in result),rows=result)

def main():
    p=argparse.ArgumentParser();p.add_argument("--artifact",required=True);p.add_argument("--mathlib",required=True);p.add_argument("--out",required=True);a=p.parse_args()
    tr,dev=load(a.artifact)
    import torch
    from transformers import AutoModelForCausalLM,AutoTokenizer
    from peft import LoraConfig,get_peft_model,PeftModel
    torch.manual_seed(42);torch.set_num_threads(2)
    name,rev,arch=BASES["qwen"];kw=dict(revision=rev,trust_remote_code=False)
    tok=AutoTokenizer.from_pretrained(name,**kw)
    base=AutoModelForCausalLM.from_pretrained(name,torch_dtype=torch.float32,low_cpu_mem_usage=True,**kw)
    if base.config.model_type!=arch:raise RuntimeError("architecture")
    for k in ("temperature","top_p","top_k"):setattr(base.generation_config,k,None)
    fit=[]
    for r in tr:
        prefix=tok.encode(prompt(tok,r),add_special_tokens=False);target=tok.encode(r["proof"],add_special_tokens=False)+[tok.eos_token_id]
        if len(prefix)+len(target)<=768:fit.append((r,prefix,target))
    if len(fit)<16 or len({r["topic"] for r,_,_ in fit})<4:raise RuntimeError("training context gate")
    before=evaluate(base,tok,dev,a.mathlib)
    model=get_peft_model(base,LoraConfig(task_type="CAUSAL_LM",r=8,lora_alpha=16,lora_dropout=0,target_modules=["q_proj","v_proj"]))
    params=[v for v in model.parameters() if v.requires_grad];opt=torch.optim.AdamW(params,lr=1e-4)
    rng=random.Random(42);model.train();losses=[];t=time.monotonic()
    for epoch in range(2):
        rng.shuffle(fit)
        for _,prefix,target in fit:
            ids=torch.tensor([prefix+target]);labels=torch.tensor([[-100]*len(prefix)+target])
            opt.zero_grad(set_to_none=True);loss=model(input_ids=ids,labels=labels,use_cache=False).loss
            if not torch.isfinite(loss):raise RuntimeError("nonfinite loss")
            loss.backward();torch.nn.utils.clip_grad_norm_(params,1.0);opt.step();losses.append(float(loss.detach()))
        print(json.dumps(dict(epoch=epoch+1,steps=len(losses)),ensure_ascii=False),flush=True)
    train_seconds=time.monotonic()-t
    after=evaluate(model,tok,dev,a.mathlib)
    out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    adapter=out/"adapter";model.save_pretrained(adapter,safe_serialization=True)
    restored=PeftModel.from_pretrained(model.unload(),adapter)
    reloaded=evaluate(restored,tok,dev[:1],a.mathlib)
    if reloaded["rows"][0]["response"]!=after["rows"][0]["response"]:raise RuntimeError("reload mismatch")
    weight=adapter/"adapter_model.safetensors"
    report=dict(source_run=SOURCE_RUN,source_artifact=SOURCE_ARTIFACT,source_digest=SOURCE_DIGEST,base=name,revision=rev,
       source_train=len(tr),fit_train=len(fit),train_topics=dict(Counter(r["topic"] for r,_,_ in fit)),steps=len(losses),train_seconds=train_seconds,
       trainable=sum(v.numel() for v in params),losses=losses,weight_sha256=digest(weight.read_bytes()),weight_bytes=weight.stat().st_size,
       train_sha256=digest((Path(a.artifact)/"train.jsonl").read_bytes()),dev_sha256=digest((Path(a.artifact)/"dev.jsonl").read_bytes()),
       before=before,after=after,reload_first_matches=True,
       scope="pure neural single-tactic generation then offline kernel scoring, formal goals, original library may contain theorem; no natural-language proof certification")
    try:
        import resource
        report["peak_rss_kib_linux"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    except ImportError:report["peak_rss_kib_linux"]=None
    (out/"metrics.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({**{k:v for k,v in report.items() if k not in ("losses","before","after")},"before":{k:v for k,v in before.items() if k!="rows"},"after":{k:v for k,v in after.items() if k!="rows"}},ensure_ascii=False),flush=True)
if __name__=="__main__":main()
