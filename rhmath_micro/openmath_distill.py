"""开放强教师推导蒸馏；答案一致性筛选，不是完整证明认证。"""
import argparse,hashlib,json,re,time,random,itertools,unicodedata
from collections import Counter
from fractions import Fraction
from pathlib import Path
from .math_backbone_probe import terminal,eval_score
from .reasoning_curriculum import generate
from .compare import BASES
SOURCE="nvidia/OpenMathInstruct-2"
REVISION="469216e3f46f4dacf476b382e192485ea51a143e"
FIELDS={"problem","generated_solution","expected_answer","problem_source"}
def digest(b):return hashlib.sha256(b).hexdigest()
def qkey(q):return digest(" ".join(unicodedata.normalize("NFKC",q).lower().split()).encode())
def check(row):
    if not isinstance(row,dict) or not FIELDS<=set(row) or any(not isinstance(row[k],str) for k in FIELDS):return None,"schema"
    if row["problem_source"].strip().lower() not in ("math","math_train"):return None,"source"
    q,s,a=(row[k].strip() for k in ("problem","generated_solution","expected_answer"))
    if not 30<=len(q)<=1400 or not 120<=len(s)<=3600 or not 1<=len(a)<=100:return None,"length"
    if re.search(r"<(?:think|/think|tool|/tool)|\b(?:sorry|admit)\b|\x60{3}|<\|",s,re.I) or "<|" in q:return None,"unapproved_text"
    ans=terminal("Answer: "+a);observed=terminal(s)
    if ans is None or observed is None or Fraction(observed)!=Fraction(ans):return None,"answer_mismatch_or_format"
    k=qkey(q)
    return dict(key=k,question=q,solution=s,answer=ans,partition="dev" if int(k[:8],16)%5==0 else "train",solution_sha256=digest(s.encode())),None
def select(rows,blocked,limit=256,dev_limit=16):
    output={"train":[],"dev":[]};seen=set(blocked);rejected=Counter();sources=Counter();examined=0
    for row in rows:
        examined+=1
        if isinstance(row,dict):sources[str(row.get("problem_source","missing"))]+=1
        r,why=check(row)
        if why:rejected[why]+=1;continue
        if r["key"] in seen:rejected["duplicate_or_blocked"]+=1;continue
        seen.add(r["key"]);p=r["partition"];cap=limit if p=="train" else dev_limit
        if len(output[p])>=cap:rejected["cap"]+=1;continue
        output[p].append(r)
        if len(output["train"])>=limit and len(output["dev"])>=dev_limit:break
    return output,dict(examined=examined,source_counts=dict(sources),rejections=dict(rejected),accepted={k:len(v) for k,v in output.items()})
def blocked_keys(folder):
    keys=set()
    for p in Path(folder).glob("*.json"):
        if p.stat().st_size>3_000_000:raise ValueError("evaluation file budget")
        for row in json.loads(p.read_text(encoding="utf-8")):
            for n in (1,2,3):
                q=row.get(f"problem_v{n}")
                if isinstance(q,str):keys.add(qkey(q))
    if len(keys)<1000:raise ValueError("evaluation exclusion unavailable")
    for r in generate("dev",2,20261208):keys.add(qkey(r["question"]))
    return keys
def prompt(tok,q):
    return tok.apply_chat_template([{"role":"user","content":q+"\nGive a concise mathematical derivation. End with the exact integer or fraction in a boxed expression or on a line starting Answer:."}],tokenize=False,add_generation_prompt=True,enable_thinking=False)
def evaluate(model,tok,rows,max_new=768,max_seconds=120,retain_response=False):
    import torch
    model.eval();out=[]
    for r in rows:
        ids=tok(prompt(tok,r["question"]),return_tensors="pt",add_special_tokens=False).input_ids
        t=time.monotonic()
        if ids.shape[1]>768:raise ValueError("eval context")
        print(json.dumps(dict(eval_start=r["key"],prompt_tokens=ids.shape[1],max_new=max_new)),flush=True)
        with torch.no_grad():seq=model.generate(ids,attention_mask=torch.ones_like(ids),max_new_tokens=max_new,max_time=max_seconds,do_sample=False,use_cache=True,pad_token_id=tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id)
        gen=seq[0,ids.shape[1]:];eos=model.generation_config.eos_token_id;eos=[eos] if isinstance(eos,int) else (eos or [])
        cut=not len(gen) or int(gen[-1]) not in eos;raw=tok.decode(gen,skip_special_tokens=True)
        row=dict(key=r["key"],response_sha256=digest(raw.encode()),tokens=len(gen),seconds=time.monotonic()-t,**eval_score(raw,r["answer"],cut))
        if retain_response:row["response"]=raw
        out.append(row);print(json.dumps(row),flush=True)
    return dict(total=len(out),correct=sum(r["relaxed"] for r in out),strict=sum(r["strict"] for r in out),truncated=sum(r["truncated"] for r in out),tokens=sum(r["tokens"] for r in out),seconds=sum(r["seconds"] for r in out),rows=out)
def main():
    p=argparse.ArgumentParser();p.add_argument("--blocked",required=True);p.add_argument("--out",required=True);p.add_argument("--scan",type=int,default=60000);p.add_argument("--audit-only",action="store_true");p.add_argument("--revision");p.add_argument("--previous-audit");p.add_argument("--max-updates",type=int,default=128);a=p.parse_args()
    if not 100<=a.scan<=100000 or not 96<=a.max_updates<=256:raise ValueError("scan/update budget")
    if not a.audit_only:
        import torch
        torch.set_num_threads(2);torch.set_num_interop_threads(1);torch.manual_seed(42)
    from datasets import load_dataset
    blocked=blocked_keys(a.blocked)
    from huggingface_hub import HfApi
    info=HfApi().dataset_info(SOURCE,revision=a.revision or REVISION)
    revision=info.sha
    if revision!=(a.revision or REVISION) or not isinstance(revision,str) or not re.fullmatch(r"[0-9a-f]{40}",revision):raise RuntimeError("invalid resolved revision")
    card=info.card_data
    if card is None or card.license!="cc-by-4.0":raise RuntimeError("dataset license changed or missing")
    print(json.dumps(dict(resolved_revision=revision,license=card.license)),flush=True)
    ds=load_dataset(SOURCE,revision=revision,split="train_1M",streaming=True)
    iterator=iter(ds)
    try:
        data,stats=select(itertools.islice(iterator,a.scan),blocked)
    finally:
        close=getattr(iterator,"close",None)
        if close is not None:close()
        del iterator,ds
        import gc
        gc.collect()
    folder=Path(a.out);folder.mkdir(parents=True,exist_ok=True)
    report=dict(source=SOURCE,revision=revision,license="CC-BY-4.0",split="train_1M",excluded_question_hashes=len(blocked),**stats,scope="teacher final-answer agreement; exact question separation only")
    (folder/"audit.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8");print(json.dumps(report),flush=True)
    if a.audit_only:return
    if len(data["train"])<96 or len(data["dev"])<8:
        report["status"]="insufficient_admitted_examples"
        (folder/"audit.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
        return
    import torch
    from transformers import AutoTokenizer,AutoModelForCausalLM
    from peft import LoraConfig,get_peft_model,PeftModel
    name,rev,arch=BASES["qwen"];kw=dict(revision=rev,trust_remote_code=False)
    tok=AutoTokenizer.from_pretrained(name,**kw)
    base=AutoModelForCausalLM.from_pretrained(name,torch_dtype=torch.bfloat16,low_cpu_mem_usage=True,**kw)
    if base.config.model_type!=arch:raise RuntimeError("architecture")
    for k in ("temperature","top_p","top_k"):setattr(base.generation_config,k,None)
    train=[]
    for r in data["train"]:
        prefix=tok.encode(prompt(tok,r["question"]),add_special_tokens=False);target=tok.encode(r["solution"]+"\nAnswer: "+r["answer"],add_special_tokens=False)+[tok.eos_token_id]
        if len(prefix)+len(target)<=768:train.append((r,prefix,target))
    if len(train)<96:raise RuntimeError("insufficient complete context-fitting examples")
    dev=data["dev"][:4];academic=[]
    for r in generate("dev",2,20261208):
        if not any(v["topic"]==r["topic"] for v in academic):academic.append(r)
    academic=academic[:4]
    if len(academic)!=4 or len(dev)!=4:raise ValueError("evaluation count")
    if {r["key"] for r,_,_ in train}&{r["key"] for r in dev}:raise RuntimeError("overlap")
    manifest={k:[dict(key=r["key"],solution_sha256=r["solution_sha256"]) for r in rows] for k,rows in data.items()}
    manifest["fit_train_keys"]=[r["key"] for r,_,_ in train]
    if a.previous_audit:
        old=json.loads((Path(a.previous_audit)/"manifest.json").read_text(encoding="utf-8"))
        for k in ("train","dev","fit_train_keys"):
            if old.get(k)!=manifest[k]:raise ValueError("frozen previous admission mismatch "+k)
    train.sort(key=lambda r:digest(("openmath-stage1:"+r[0]["key"]).encode()))
    train=train[:a.max_updates]
    manifest["stage_train_keys"]=[r["key"] for r,_,_ in train]
    manifest["teacher_eval_keys"]=[r["key"] for r in dev]
    manifest["academic_eval_keys"]=[r["key"] for r in academic]
    (folder/"manifest.json").write_text(json.dumps(manifest,indent=2),encoding="utf-8")
    print(json.dumps(dict(stage="fit_ready",fit_total=len(manifest["fit_train_keys"]),selected=len(train),target_tokens=sum(len(t) for _,_,t in train))),flush=True)
    model=get_peft_model(base,LoraConfig(task_type="CAUSAL_LM",r=8,lora_alpha=16,lora_dropout=0,target_modules=["q_proj","v_proj"]))
    params=[v for v in model.parameters() if v.requires_grad];opt=torch.optim.AdamW(params,lr=5e-5)
    random.Random(42).shuffle(train);model.train();losses=[];tokens=0;t=time.monotonic()
    def checkpoint():
        # 每个阶段独立落盘，保留完整训练记录；未评分的权重不能自动升级。
        path=folder/("checkpoint-%03d"%len(losses));model.save_pretrained(path,safe_serialization=True)
        state=dict(status="trained_not_evaluated",base=name,base_revision=rev,steps=len(losses),target_tokens=tokens,
            train_keys=[r["key"] for r,_,_ in train[:len(losses)]],weight_sha256=digest((path/"adapter_model.safetensors").read_bytes()),training_seconds=time.monotonic()-t)
        (path/"stage.json").write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding="utf-8")
        print(json.dumps(state),flush=True)
    print(json.dumps(dict(stage="training_start",updates=len(train))),flush=True)
    for i,(_,prefix,target) in enumerate(train):
        ids=torch.tensor([prefix+target]);labels=torch.tensor([[-100]*len(prefix)+target])
        opt.zero_grad(set_to_none=True);loss=model(input_ids=ids,labels=labels,use_cache=False).loss
        if not torch.isfinite(loss):raise RuntimeError("nonfinite loss")
        loss.backward();torch.nn.utils.clip_grad_norm_(params,1.0);opt.step();losses.append(float(loss.detach()));tokens+=len(target)
        if (i+1)%8==0:print(json.dumps(dict(step=i+1,loss=losses[-1])),flush=True)
        if (i+1)%32==0 or i+1==len(train):checkpoint()
    elapsed=time.monotonic()-t
    adapter=folder/"adapter";model.save_pretrained(adapter,safe_serialization=True)
    report.update(status="trained_not_evaluated",base=name,base_revision=rev,dtype="bfloat16",fit_train=len(train),steps=len(losses),target_tokens=tokens,training_seconds=elapsed,trainable=sum(v.numel() for v in params),losses=losses,weight_sha256=digest((adapter/"adapter_model.safetensors").read_bytes()))
    (folder/"metrics.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(dict(stage="baseline_frozen_adapter_disabled",steps=len(losses))),flush=True)
    # LoRA不更新基座，关闭适配器后获取相同基座对照；评测之前先保存训练成果。
    with model.disable_adapter():
        before={"teacher_dev":evaluate(model,tok,dev),"academic_dev":evaluate(model,tok,academic)}
    report["before"]=before
    (folder/"metrics.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    after={"teacher_dev":evaluate(model,tok,dev),"academic_dev":evaluate(model,tok,academic)}
    report["after"]=after
    (folder/"metrics.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    restored=PeftModel.from_pretrained(model.unload(),adapter)
    reloaded=evaluate(restored,tok,dev[:1])
    if reloaded["rows"][0]["truncated"] or after["teacher_dev"]["rows"][0]["truncated"]:
        # 非EOS停止不能作严格重载一致性判断；保留结果，标记未验收。
        report["reload_first_matches"]=None
    else:
        report["reload_first_matches"]=reloaded["rows"][0]["response_sha256"]==after["teacher_dev"]["rows"][0]["response_sha256"]
        if not report["reload_first_matches"]:raise RuntimeError("reload mismatch")
    report["status"]="completed"
    try:
        import resource
        report["peak_rss_kib_linux"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    except ImportError:report["peak_rss_kib_linux"]=None
    (folder/"metrics.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    summary={k:v for k,v in report.items() if k not in ("losses","before","after")}
    for k,v in (("before",before),("after",after)):summary[k]={g:{a:b for a,b in m.items() if a!="rows"} for g,m in v.items()}
    print(json.dumps(summary,ensure_ascii=False),flush=True)
if __name__=="__main__":main()
