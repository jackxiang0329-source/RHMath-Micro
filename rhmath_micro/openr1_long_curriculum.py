"""开放R1完整推导长度分层、保守准入及首批长推导权重训练。"""
import argparse,hashlib,itertools,json,random,re,time
from collections import Counter
from fractions import Fraction
from pathlib import Path
from .openmath_distill import blocked_keys,qkey,digest
from .math_backbone_probe import terminal,eval_score
from .compare import BASES

SOURCE="open-r1/OpenR1-Math-220k"
REVISION="e4e141ec9dea9f8326f4d347be56105859b2bd68"
BUCKETS=((256,1023),(1024,2047),(2048,4095),(4096,8191),(8192,16383),(16384,32768))
def bucket(n):
    for lo,hi in BUCKETS:
        if lo<=n<=hi:return f"{lo}-{hi}"
    return None
def trace_text(raw):
    if not isinstance(raw,str) or not 120<=len(raw)<=150000:return None
    raw=raw.strip()
    # 仅允许一个明确的思考结束边界，保留其前后数学内容，不截断推导。
    if raw.startswith("<think>"):
        if raw.count("</think>")!=1:return None
        raw=raw[len("<think>"):].lstrip()
    if raw.count("</think>")==1:
        reasoning,final=raw.split("</think>")
        if not reasoning.strip() or not final.strip():return None
        raw=reasoning.strip()+"\n\n"+final.strip()
    elif "</think>" in raw:return None
    if re.search(r"<(?:/?think|/?tool|/?analysis|/?assistant)|<\||\x60{3}|\b(?:sorry|admit)\b",raw,re.I):return None
    return raw
def admit(row,tokenizer,blocked):
    if not isinstance(row,dict):return None,"schema"
    q,a=row.get("problem"),row.get("answer")
    src=row.get("source")
    if not isinstance(q,str) or not isinstance(a,str) or not isinstance(src,str) or not src.strip() or not 20<=len(q)<=3000 or not 1<=len(a)<=200:return None,"schema"
    # 明确标为测试、AIME/AMC来源的记录不训练；其余来源仍可能存在预训练污染。
    if re.search(r"test|eval|aime|amc",src,re.I):return None,"excluded_source"
    if re.search(r"<\||<think|</think>|<tool",q,re.I):return None,"question_control"
    k=qkey(q)
    if k in blocked:return None,"blocked_or_duplicate"
    a=terminal("Answer: "+a.strip()) or terminal(a.strip())
    if a is None:return None,"reference_format"
    fields=[row.get(n) for n in ("generations","is_reasoning_complete","correctness_math_verify")]
    if not all(isinstance(v,list) for v in fields) or not 1<=len(fields[0])<=8 or len({len(v) for v in fields})!=1:return None,"unaligned_flags"
    stops=row.get("finish_reasons")
    if stops is not None and (not isinstance(stops,list) or len(stops)!=len(fields[0])):return None,"unaligned_finish"
    choices=[]
    for i,(raw,complete,valid) in enumerate(zip(*fields)):
        if complete is not True or valid is not True:continue
        if stops is not None and stops[i] not in ("stop","eos","eos_token"):continue
        text=trace_text(raw)
        if text is None:continue
        ans=terminal(text)
        if ans is None or Fraction(ans)!=Fraction(a):continue
        if any(t and t in text for t in tokenizer.all_special_tokens):continue
        target=tokenizer.encode(text+"\nAnswer: "+a,add_special_tokens=False)+[tokenizer.eos_token_id]
        b=bucket(len(target))
        if b is None:continue
        choices.append(dict(key=k,question=q,answer=a,source=src,trace_sha256=digest(text.encode()),generation_index=i,target=target,bucket=b,
            partition="dev" if int(k[:8],16)%5==0 else "train"))
    if not choices:return None,"no_complete_verified_rational_trace"
    # 每题最多一条，固定选择最短的通过轨迹，避免无意义冗长。
    return min(choices,key=lambda x:(len(x["target"]),x["generation_index"])),None
def select(rows,tok,blocked,cap=12):
    seen=set(blocked);rejected=Counter();counts=Counter();groups={};sources=Counter();n=0
    for r in rows:
        n+=1
        item,reason=admit(r,tok,seen)
        if reason:rejected[reason]+=1;continue
        seen.add(item["key"]);k=(item["partition"],item["bucket"]);counts[k]+=1;sources[item["source"]]+=1
        g=groups.setdefault(k,[])
        if len(g)<cap:g.append(item)
    return groups,dict(examined=n,eligible=sum(counts.values()),bucket_counts={p+":"+b:v for (p,b),v in counts.items()},source_counts=dict(sources),rejected=dict(rejected))
def prompt(tok,q):
    return tok.apply_chat_template([{"role":"user","content":q+"\nSolve independently. Show the complete mathematical derivation and finish with Answer: followed by an exact integer or fraction."}],tokenize=False,add_generation_prompt=True,enable_thinking=False)
def choose_fit(groups,tok,per_bucket=8,dev_per_bucket=2):
    if not 8<=per_bucket<=16 or not 2<=dev_per_bucket<=4:raise ValueError('selection budget')
    train=[]
    # 首批只实际训练短与1K～2K轨迹，长于2K的仅审计，不进行截断。
    for b in ("256-1023","1024-2047"):
        candidates=groups.get(("train",b),[])
        selected=[]
        for r in candidates:
            ids=tok.encode(prompt(tok,r["question"]),add_special_tokens=False)
            if len(ids)+len(r["target"])<=2304:selected.append((r,ids))
            if len(selected)==per_bucket:break
        train.extend(selected)
    dev=[]
    for b in ("256-1023","1024-2047"):
        valid=[r for r in groups.get(("dev",b),[]) if len(tok.encode(prompt(tok,r["question"]),add_special_tokens=False))<=768]
        dev.extend(valid[:dev_per_bucket])
    counts=Counter(r["bucket"] for r,_ in train)
    eligible=len(counts)==2 and all(v==per_bucket for v in counts.values()) and len(dev)==2*dev_per_bucket and len({r["bucket"] for r in dev})==2
    if {r["key"] for r,_ in train}&{r["key"] for r in dev}:raise RuntimeError("partition overlap")
    return train,dev,eligible
def audit_report(stats,train,dev,eligible,**meta):
    def record(r):return {k:v for k,v in r.items() if k not in ("question","answer","target")}|{"target_tokens":len(r["target"])}
    return dict(**meta,**stats,selected_train=[record(r) for r,_ in train],selected_dev=[record(r) for r in dev],training_eligible=bool(eligible))

def stop_reason(gen,eos,budget):
    if len(gen) and int(gen[-1]) in eos:return 'eos'
    return 'token_budget' if len(gen)>=budget else 'early_stop_or_time_budget'

def paired_summary(before,after):
    a={r['key']:r for r in before['rows']};b={r['key']:r for r in after['rows']}
    if len(a)!=len(before['rows']) or len(b)!=len(after['rows']) or set(a)!=set(b):raise ValueError('paired evaluation mismatch')
    return dict(total=len(a),gained=sum(not a[k]['correct'] and b[k]['correct'] for k in a),lost=sum(a[k]['correct'] and not b[k]['correct'] for k in a),both_correct=sum(a[k]['correct'] and b[k]['correct'] for k in a),before_seconds=sum(a[k]['seconds'] for k in a),after_seconds=sum(b[k]['seconds'] for k in a),before_tokens=sum(a[k]['tokens'] for k in a),after_tokens=sum(b[k]['tokens'] for k in a))

def evaluate(model,tok,rows,max_new=2048,max_seconds=120):
    import torch
    model.eval();out=[]
    for r in rows:
        ids=tok(prompt(tok,r["question"]),return_tensors="pt",add_special_tokens=False).input_ids
        if ids.shape[1]>768:raise ValueError("prompt budget")
        start=time.monotonic()
        print(json.dumps(dict(eval_start=r['key'],budget=max_new,max_seconds=max_seconds)),flush=True)
        with torch.no_grad():
            seq=model.generate(ids,attention_mask=torch.ones_like(ids),max_new_tokens=max_new,max_time=max_seconds,do_sample=False,use_cache=True,pad_token_id=tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id)
        gen=seq[0,ids.shape[1]:];eos=model.generation_config.eos_token_id;eos=[eos] if isinstance(eos,int) else (eos or [])
        reason=stop_reason(gen,eos,max_new);cut=reason!='eos';raw=tok.decode(gen,skip_special_tokens=True)
        sc=eval_score(raw,r["answer"],cut)
        out.append(dict(key=r["key"],bucket=r["bucket"],tokens=len(gen),seconds=time.monotonic()-start,response_sha256=digest(raw.encode()),correct=sc["relaxed"],truncated=cut,stop_reason=reason))
        print(json.dumps(out[-1]),flush=True)
    return dict(total=len(out),correct=sum(r["correct"] for r in out),truncated=sum(r["truncated"] for r in out),seconds=sum(r["seconds"] for r in out),tokens=sum(r["tokens"] for r in out),rows=out)
def main():
    p=argparse.ArgumentParser();p.add_argument("--blocked",required=True);p.add_argument("--out",required=True);p.add_argument("--scan",type=int,default=4000);p.add_argument("--revision",default=REVISION);p.add_argument("--audit-only",action="store_true");p.add_argument("--per-bucket",type=int,default=12);p.add_argument("--dev-per-bucket",type=int,default=4);a=p.parse_args()
    if not 100<=a.scan<=5000 or not 8<=a.per_bucket<=16 or not 2<=a.dev_per_bucket<=4:raise ValueError("scan/selection budget")
    from datasets import load_dataset
    from huggingface_hub import HfApi
    from transformers import AutoTokenizer
    info=HfApi().dataset_info(SOURCE,revision=a.revision);rev=info.sha
    if rev!=a.revision or not isinstance(rev,str) or not re.fullmatch(r"[0-9a-f]{40}",rev) or info.card_data is None or info.card_data.license!="apache-2.0":raise ValueError("source revision/license")
    print(json.dumps(dict(resolved_revision=rev,license=info.card_data.license)),flush=True)
    name,modelrev,arch=BASES["minicpm"];kw=dict(revision=modelrev,trust_remote_code=False)
    tok=AutoTokenizer.from_pretrained(name,**kw)
    if tok.eos_token_id is None:raise ValueError("missing EOS")
    blocked=blocked_keys(a.blocked)
    ds=load_dataset(SOURCE,"default",revision=rev,split="train",streaming=True)
    it=iter(ds)
    try:groups,stats=select(itertools.islice(it,a.scan),tok,blocked,cap=24)
    finally:
        close=getattr(it,"close",None)
        if close:close()
        del it,ds
    train,dev,eligible=choose_fit(groups,tok,a.per_bucket,a.dev_per_bucket)
    out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    report=audit_report(stats,train,dev,eligible,source=SOURCE,revision=rev,license="Apache-2.0",config="default",split="train",model=name,model_revision=modelrev,blocked=len(blocked),per_bucket=a.per_bucket,dev_per_bucket=a.dev_per_bucket,scope="upstream Math Verify and complete flags, own terminal rational agreement; no independent step validation; exact dedup only; no published source text")
    (out/"audit.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k not in ("selected_train","selected_dev")}),flush=True)
    if a.audit_only or not eligible:return
    import torch
    from transformers import AutoModelForCausalLM
    from peft import LoraConfig,get_peft_model,PeftModel
    torch.manual_seed(42);torch.set_num_threads(2)
    base=AutoModelForCausalLM.from_pretrained(name,torch_dtype=torch.bfloat16,low_cpu_mem_usage=True,**kw)
    if base.config.model_type!=arch:raise ValueError("architecture")
    for k in ("temperature","top_p","top_k"):setattr(base.generation_config,k,None)
    model=get_peft_model(base,LoraConfig(task_type="CAUSAL_LM",r=8,lora_alpha=16,lora_dropout=0,target_modules=["q_proj","v_proj"]))
    model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant":False})
    model.enable_input_require_grads()
    params=[p for p in model.parameters() if p.requires_grad];opt=torch.optim.AdamW(params,lr=5e-5)
    random.Random(42).shuffle(train);model.train();losses=[];t=time.monotonic()
    def checkpoint():
        path=out/("checkpoint-%03d"%len(losses));model.save_pretrained(path,safe_serialization=True)
        state=dict(status="trained_not_evaluated",steps=len(losses),model=name,model_revision=modelrev,target_tokens=sum(len(r["target"]) for r,_ in train[:len(losses)]),train_keys=[r["key"] for r,_ in train[:len(losses)]],losses=list(losses),weight_sha256=digest((path/"adapter_model.safetensors").read_bytes()),training_seconds=time.monotonic()-t)
        (path/"stage.json").write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding="utf-8")
        print(json.dumps(state),flush=True)
    for i,(r,pre) in enumerate(train):
        target=r["target"]
        ids=torch.tensor([pre+target]);labels=torch.tensor([[-100]*len(pre)+target])
        opt.zero_grad(set_to_none=True);loss=model(input_ids=ids,labels=labels,use_cache=False).loss
        if not torch.isfinite(loss):raise RuntimeError("nonfinite")
        loss.backward();torch.nn.utils.clip_grad_norm_(params,1.0,error_if_nonfinite=True);opt.step();losses.append(float(loss.detach()))
        print(json.dumps(dict(step=i+1,target_tokens=len(target),loss=losses[-1])),flush=True)
        if (i+1)%8==0 or i+1==len(train):checkpoint()
    train_seconds=time.monotonic()-t
    model.gradient_checkpointing_disable()
    model.save_pretrained(out/"adapter",safe_serialization=True)
    # 先保存权重再评测，避免推理超时丢失训练成果；冻结底座禁用适配器作为同预算基线。
    report.update(status="trained_not_evaluated",steps=len(losses),train_target_tokens=sum(len(r["target"]) for r,_ in train),training_seconds=train_seconds,losses=losses,
      trainable=sum(v.numel() for v in params),weight_sha256=digest((out/"adapter/adapter_model.safetensors").read_bytes()),eval_budget=dict(max_new=2048,soft_seconds=120))
    def save_report():
        (out/"metrics.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    save_report()
    with model.disable_adapter():
        before=evaluate(model,tok,dev)
    report["before"]=before;save_report()
    after=evaluate(model,tok,dev)
    report["after"]=after;report["paired"]=paired_summary(before,after)
    # 原试验每桶前两条开发题；扩展题单列，不能混淆新旧评测。
    original={r["key"] for b in ("256-1023","1024-2047") for r in [v for v in dev if v["bucket"]==b][:2]}
    for label,keys in (("original_dev",original),("additional_dev",{r["key"] for r in dev}-original)):
        report[label]=paired_summary({"rows":[r for r in before["rows"] if r["key"] in keys]},{"rows":[r for r in after["rows"] if r["key"] in keys]})
    save_report()
    restored=PeftModel.from_pretrained(model.unload(),out/"adapter")
    replay=evaluate(restored,tok,dev[:1])
    if replay["rows"][0]["truncated"] or after["rows"][0]["truncated"]:
        report["reload_first_matches"]=None
    else:
        report["reload_first_matches"]=replay["rows"][0]["response_sha256"]==after["rows"][0]["response_sha256"]
        if not report["reload_first_matches"]:raise RuntimeError("reload mismatch")
    report["status"]="completed"
    try:
        import resource
        report["peak_rss_kib_linux"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    except ImportError:report["peak_rss_kib_linux"]=None
    (out/"metrics.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({**{k:v for k,v in report.items() if k not in ("selected_train","selected_dev","losses","before","after")},"before":{k:v for k,v in before.items() if k!="rows"},"after":{k:v for k,v in after.items() if k!="rows"}},ensure_ascii=False),flush=True)
if __name__=="__main__":main()
