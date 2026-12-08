"""模型本体定理假设辨析监督，分别评估条件、证据、成对正确与未训练家族迁移。"""
import argparse,hashlib,json,random,time
from collections import defaultdict
from pathlib import Path
from .assumption_curriculum import generate,transfer,score
from .compare import BASES

def dataset():
    train=generate("train",8,42)
    pool=generate("dev",2,20261208)
    chosen={}
    for r in sorted(pool,key=lambda r:r["pair_id"]):chosen.setdefault(r["topic"],r["pair_id"])
    dev=[r for r in pool if chosen[r["topic"]]==r["pair_id"]]
    unseen=transfer()
    if (len(train),len(dev),len(unseen))!=(96,12,6):raise ValueError("curriculum count")
    sets=dict(train=train,dev=dev,transfer=unseen)
    for field in ("key","question","pair_id"):
        for a,b in (("train","dev"),("train","transfer"),("dev","transfer")):
            if {r[field] for r in sets[a]}&{r[field] for r in sets[b]}:raise ValueError("split overlap "+field)
    if {r["topic"] for r in train}&{r["topic"] for r in unseen}:raise ValueError("transfer family overlap")
    for rows in sets.values():
        pairs=defaultdict(set)
        for r in rows:
            pairs[r["pair_id"]].add(r["reference"]["holds"])
            if not score(r["target"],r["reference"])["all_correct"]:raise ValueError("invalid reference")
        if any(v!={True,False} for v in pairs.values()) or len(pairs)*2!=len(rows):raise ValueError("unbalanced pair")
    return sets

def aggregate(rows):
    pairs=defaultdict(list)
    for r in rows:pairs[r["pair_id"]].append(r)
    if any(len(v)!=2 or {r["reference_holds"] for r in v}!={True,False} for v in pairs.values()):raise ValueError("incomplete pair")
    fields=("format_ok","condition_correct","evidence_correct","all_correct","truncated")
    return dict(total=len(rows),**{f:sum(r[f] for r in rows) for f in fields},
       pairs=len(pairs),both_correct=sum(all(r["all_correct"] for r in v) for v in pairs.values()),
       true_condition_correct=sum(r["condition_correct"] for r in rows if r["reference_holds"]),
       false_condition_correct=sum(r["condition_correct"] for r in rows if not r["reference_holds"]),
       seconds=sum(r["seconds"] for r in rows),tokens=sum(r["tokens"] for r in rows))

def prompt(tok,q):
    return tok.apply_chat_template([{"role":"user","content":q+'\n独立分析条件与定理，给出严谨推导和精确证据。最后一行只写结论：{"holds":true或false,"evidence":"精确整数或分数"}。'}],
      tokenize=False,add_generation_prompt=True,enable_thinking=False)

def evaluate(model,tok,rows,max_new):
    import torch
    model.eval();result=[]
    for r in rows:
        ids=tok(prompt(tok,r["question"]),return_tensors="pt",add_special_tokens=False).input_ids
        if ids.shape[1]>1024:raise ValueError("evaluation prompt budget")
        t=time.monotonic()
        with torch.no_grad():
            seq=model.generate(ids,attention_mask=torch.ones_like(ids),max_new_tokens=max_new,do_sample=False,use_cache=True,pad_token_id=tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id)
        gen=seq[0,ids.shape[1]:];eos=model.generation_config.eos_token_id;eos=[eos] if isinstance(eos,int) else (eos or [])
        cut=len(gen)==max_new and int(gen[-1]) not in eos;raw=tok.decode(gen,skip_special_tokens=True)
        result.append(dict(key=r["key"],topic=r["topic"],pair_id=r["pair_id"],reference_holds=r["reference"]["holds"],response=raw,tokens=len(gen),seconds=time.monotonic()-t,truncated=cut,**score(raw,r["reference"],cut)))
    return dict(**aggregate(result),rows=result)

def main():
    p=argparse.ArgumentParser();p.add_argument("--base",choices=("qwen","minicpm"),default="qwen");p.add_argument("--out",required=True);p.add_argument("--max-new",type=int,default=1024);a=p.parse_args()
    if not 256<=a.max_new<=2048:p.error("generation budget")
    sets=dataset()
    import torch
    from transformers import AutoTokenizer,AutoModelForCausalLM
    from peft import LoraConfig,get_peft_model,PeftModel
    torch.manual_seed(42);torch.set_num_threads(2)
    name,rev,arch=BASES[a.base];kw=dict(revision=rev,trust_remote_code=False)
    tok=AutoTokenizer.from_pretrained(name,**kw);base=AutoModelForCausalLM.from_pretrained(name,torch_dtype=torch.bfloat16,low_cpu_mem_usage=True,**kw)
    if base.config.model_type!=arch or tok.eos_token_id is None:raise ValueError("architecture/EOS")
    for k in ("temperature","top_p","top_k"):setattr(base.generation_config,k,None)
    fit=[]
    for r in sets["train"]:
        pre=tok.encode(prompt(tok,r["question"]),add_special_tokens=False);target=tok.encode(r["target"],add_special_tokens=False)+[tok.eos_token_id]
        if not pre or not target or len(pre)+len(target)>1536:raise ValueError("complete context budget")
        fit.append((r["key"],pre,target))
    out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    hashes={}
    for k,v in sets.items():
        raw="".join(json.dumps(r,ensure_ascii=False)+"\n" for r in v).encode()
        (out/(k+".jsonl")).write_bytes(raw);hashes[k]=hashlib.sha256(raw).hexdigest()
    before={k:evaluate(base,tok,sets[k],a.max_new) for k in ("dev","transfer")}
    model=get_peft_model(base,LoraConfig(task_type="CAUSAL_LM",r=8,lora_alpha=16,lora_dropout=0,target_modules=["q_proj","v_proj"]))
    params=[v for v in model.parameters() if v.requires_grad];opt=torch.optim.AdamW(params,lr=5e-5)
    random.Random(42).shuffle(fit);model.train();losses=[];start=time.monotonic()
    for i,(_,pre,target) in enumerate(fit):
        ids=torch.tensor([pre+target]);labels=torch.tensor([[-100]*len(pre)+target])
        opt.zero_grad(set_to_none=True);loss=model(input_ids=ids,labels=labels,use_cache=False).loss
        if not torch.isfinite(loss):raise RuntimeError("nonfinite loss")
        loss.backward();torch.nn.utils.clip_grad_norm_(params,1.0);opt.step();losses.append(float(loss.detach()))
        if (i+1)%24==0:print(json.dumps(dict(step=i+1,loss=losses[-1])),flush=True)
    elapsed=time.monotonic()-start;after={k:evaluate(model,tok,sets[k],a.max_new) for k in ("dev","transfer")}
    model.save_pretrained(out/"adapter",safe_serialization=True)
    restored=PeftModel.from_pretrained(model.unload(),out/"adapter",is_trainable=False)
    # 重载成对首题，避免单题aggregate无法计算pair。
    first=sets["dev"][0]["pair_id"];replay=evaluate(restored,tok,[r for r in sets["dev"] if r["pair_id"]==first],a.max_new)
    expected={r["key"]:r["response"] for r in after["dev"]["rows"]}
    if any(expected[r["key"]]!=r["response"] for r in replay["rows"]):raise RuntimeError("reload mismatch")
    w=out/"adapter/adapter_model.safetensors"
    report=dict(status="completed",base=name,base_revision=rev,dtype="bfloat16",train_count=len(fit),steps=len(losses),target_tokens=sum(len(t) for _,_,t in fit),train_seconds=elapsed,trainable=sum(p.numel() for p in params),losses=losses,data_sha256=hashes,max_new=a.max_new,
        weight_sha256=hashlib.sha256(w.read_bytes()).hexdigest(),weight_bytes=w.stat().st_size,reload_pair_matches=True,before=before,after=after,
        scope="pure neural hypothesis and evidence tasks; related parameter dev and authored unseen families; terminal fields, not proof-process certification or blind evaluation")
    try:
        import resource
        report["peak_rss_kib_linux"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    except ImportError:report["peak_rss_kib_linux"]=None
    (out/"metrics.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({**{k:v for k,v in report.items() if k not in ("losses","before","after")},"before":{k:{a:b for a,b in v.items() if a!="rows"} for k,v in before.items()},"after":{k:{a:b for a,b in v.items() if a!="rows"} for k,v in after.items()}},ensure_ascii=False),flush=True)
if __name__=="__main__":main()
