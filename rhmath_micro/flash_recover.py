"""固定公开蒸馏归档独立重载与先答后证配对评测，不执行训练或自动晋级。"""
import argparse
import hashlib
import json
import math
import statistics
import time
from pathlib import Path
from .flash_distill import DATASET,DATASET_REVISION,DATASET_SHA256,STUDENT,STUDENT_REVISION,heldout,save
from .reasoning_repair import prompt,score_response
from .training_gain import assess_gain
from .resource_preflight import assess,snapshot
from .local_training_guard import runtime_reason

MAX_NEW=128
MAX_SECONDS=50
SOURCE_ARTIFACT=16178391953
SOURCE_DIGEST="deff10834399438cf1938f4a9d5106c4a0ecfc9d2b357a8365ca260eeb74e3ea"

def sha(raw):return hashlib.sha256(raw).hexdigest()

def checked_archive(root):
    root=Path(root).resolve()
    def load(name):
        p=root/name
        if not p.is_file() or p.is_symlink() or p.stat().st_size>5_000_000:raise ValueError("unsafe archive metadata")
        return json.loads(p.read_text(encoding="utf-8"))
    m=load("metrics.json");manifest=load("manifest.json");steps=load("steps.json")
    identity=dict(dataset=DATASET,dataset_revision=DATASET_REVISION,dataset_sha256=DATASET_SHA256,student=STUDENT,student_revision=STUDENT_REVISION)
    if any(m.get(k)!=v for k,v in identity.items()) or m.get("status")!="trained_not_evaluated" or m.get("promotion")!="not_approved":
        raise ValueError("source identity/status mismatch")
    if manifest.get("heldout")!=heldout() or manifest.get("seed")!=42 or manifest.get("context")!=768 or manifest.get("eval_tokens")!=384:
        raise ValueError("frozen data/protocol mismatch")
    if not isinstance(steps,list) or not 1<=len(steps)<=manifest["steps"] or len(steps)!=m.get("steps"):
        raise ValueError("update count mismatch")
    if len(manifest["train"])!=manifest["steps"] or len({r["key"] for r in manifest["train"]})!=manifest["steps"]:
        raise ValueError("training manifest count/duplicate")
    if {r["key"] for r in manifest["train"]}&{r["key"] for r in manifest["heldout"]}:raise ValueError("train/dev overlap")
    for step,planned in zip(steps,manifest["train"]):
        if step["key"]!=planned["key"] or type(step["target_tokens"]) is not int or step["target_tokens"]<=0 or step["target_tokens"]!=planned["target_tokens"] or not math.isfinite(step["loss"]):
            raise ValueError("step audit mismatch")
    if sum(s["target_tokens"] for s in steps)!=m.get("target_tokens"):raise ValueError("supervised token mismatch")
    adapter=root/"adapter";cfg=load("adapter/adapter_config.json")
    if cfg.get("base_model_name_or_path")!=STUDENT or cfg.get("peft_type")!="LORA" or cfg.get("r")!=8 or set(cfg.get("target_modules",[]))!={"q_proj","v_proj"}:
        raise ValueError("unexpected adapter identity")
    w=adapter/"adapter_model.safetensors"
    if not w.is_file() or w.is_symlink() or not 0<w.stat().st_size<=100_000_000 or sha(w.read_bytes())!=m.get("weight_sha256"):
        raise ValueError("adapter digest mismatch")
    if any(p.is_symlink() or p.suffix in (".bin",".pt",".pth",".pkl") for p in adapter.iterdir()):
        raise ValueError("unsafe adapter file")
    return m,manifest,adapter

def summarize(rows):
    return dict(n=len(rows),exact=sum(r["answer_correct"] for r in rows),
        complete_exact=sum(r["correct"] for r in rows),incomplete=sum(not r["complete"] for r in rows),
        conflicts=sum(r["conflicting"] for r in rows),tokens=sum(r["tokens"] for r in rows),
        seconds=sum(r["seconds"] for r in rows),median_seconds=statistics.median([r["seconds"] for r in rows]) if rows else None)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive",type=Path,required=True);p.add_argument("--out",type=Path,required=True)
    p.add_argument("--allow-download",action="store_true");p.add_argument("--audit-only",action="store_true")
    a=p.parse_args()
    m,manifest,adapter=checked_archive(a.archive)
    a.out.mkdir(parents=True,exist_ok=False)
    report=dict(status="archive_verified",artifact_id=SOURCE_ARTIFACT,archive_digest=SOURCE_DIGEST,
        weight_sha256=m["weight_sha256"],steps=m["steps"],target_tokens=m["target_tokens"],
        training_seconds=m["training_seconds"],promotion="not_approved",
        scope="fixed public development; answer-first new protocol, complete exact not certified proof; no new training")
    save(a.out/"metrics.json",report);print(json.dumps(report),flush=True)
    if a.audit_only:return
    import torch
    from transformers import AutoTokenizer,AutoModelForImageTextToText
    from peft import PeftModel
    torch.set_num_threads(2);torch.manual_seed(42)
    deadline=time.monotonic()+25*60
    if not assess(*snapshot(),planned_gib=7)["allowed"]:raise RuntimeError("memory preflight")
    def guard():
        return runtime_reason(a.out) or ("time_budget" if time.monotonic()>=deadline else None)
    if guard():raise RuntimeError("initial guard")
    kw=dict(revision=STUDENT_REVISION,trust_remote_code=False,local_files_only=not a.allow_download)
    tok=AutoTokenizer.from_pretrained(STUDENT,**kw)
    base=AutoModelForImageTextToText.from_pretrained(STUDENT,dtype=torch.bfloat16,low_cpu_mem_usage=True,**kw)
    if base.config.model_type!="qwen3_5" or tok.eos_token_id is None:raise ValueError("student architecture")
    for k in ("temperature","top_p","top_k"):setattr(base.generation_config,k,None)
    model=PeftModel.from_pretrained(base,adapter,is_trainable=False,local_files_only=True);model.eval()
    eos=model.generation_config.eos_token_id;eos={eos} if isinstance(eos,int) else set(eos or [])
    if not eos:raise ValueError("model EOS")
    before=[];after=[]
    cases=manifest["heldout"];stop=None
    def evaluate(c):
        from transformers import StoppingCriteria,StoppingCriteriaList
        class Guard(StoppingCriteria):
            def __call__(self,input_ids,scores,**kwargs):return bool(guard())
        ids=tok(prompt(tok,c["question"]),return_tensors="pt",add_special_tokens=False).input_ids
        if ids.shape[1]+MAX_NEW>512:raise ValueError("context budget")
        t=time.monotonic()
        with torch.inference_mode():
            seq=model.generate(ids,attention_mask=torch.ones_like(ids),use_cache=True,do_sample=False,max_new_tokens=MAX_NEW,
                max_time=min(MAX_SECONDS,max(.1,deadline-time.monotonic())),
                pad_token_id=tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id,
                stopping_criteria=StoppingCriteriaList([Guard()]))
        seconds=time.monotonic()-t;gen=seq[0,ids.shape[1]:].tolist()
        complete=bool(gen and gen[-1] in eos)
        response="Answer:"+tok.decode(gen,skip_special_tokens=True)
        return dict(key=c["key"],domain=c["domain"],family=c["family"],complete=complete,
            tokens=len(gen),seconds=seconds,response=response,**score_response(response,complete,c["answer"]))
    for i,c in enumerate(cases):
        stop=guard()
        if stop:break
        # 交替前后测顺序，减少系统热态顺序偏差。每次保存完整一对。
        pair={}
        for label in (("before","after") if i%2==0 else ("after","before")):
            if guard():break
            if label=="before":
                with model.disable_adapter():pair[label]=evaluate(c)
            else:pair[label]=evaluate(c)
        if len(pair)!=2:stop=guard() or "incomplete_pair";break
        before.append(pair["before"]);after.append(pair["after"])
        save(a.out/"before.json",before);save(a.out/"after.json",after)
        print(json.dumps(dict(phase="paired",key=c["key"],before={k:v for k,v in pair["before"].items() if k!="response"},after={k:v for k,v in pair["after"].items() if k!="response"})),flush=True)
    report.update(status="evaluated_development" if len(before)==len(cases) else "partial_evaluation",
        stop_reason=stop,protocol=dict(max_new=MAX_NEW,max_seconds=MAX_SECONDS,threads=2,dtype="bfloat16",answer_first=True),
        before=summarize(before),after=summarize(after),gate=assess_gain(before,after,[c["key"] for c in cases]))
    try:
        import resource
        report["peak_rss_kib_linux"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    except ImportError:report["peak_rss_kib_linux"]=None
    save(a.out/"metrics.json",report);print(json.dumps(report),flush=True)
    if len(before)!=len(cases):raise SystemExit(2)

if __name__=="__main__":main()
