"""多策略形式证明监督：完整真实证明、逐条内核检查、固定V2继续训练。"""
import argparse,hashlib,json,random,re,subprocess,tempfile,time,textwrap
from collections import Counter
from pathlib import Path
from .herald_audit import FIELDS,TOPICS,inspect_row
from .herald_verified import DATA_SHA,DECL,FORBIDDEN,AXIOMS,context,proof_allowed
from .herald_adapt import load,evaluate as short_evaluate
from .herald_expand import TRANSFER_IDS
from .proof_v2_replay import WEIGHT,reconstruct
from .compare import BASES

# 仅固定数学库中的小范围策略，拒绝自由程序、任意宏与嵌套by。
TERM=r"[\w.₀-₉α-ωΑ-Ω' ()⟨⟩,]+"
EXTRA=re.compile(r"(?:intro(?: "+TERM+r")?|apply "+TERM+r"|have [A-Za-z_][A-Za-z0-9_']* := "+TERM+r"|constructor|left|right|symm|rfl|assumption|linarith|ring|positivity)")
def allowed(proof):
    if not isinstance(proof,str) or not 1<=len(proof)<=1800 or FORBIDDEN.search(proof) or "\t" in proof or "\r" in proof:return False
    lines=proof.splitlines()
    if not 2<=len(lines)<=12:return False
    for line in lines:
        indent=len(line)-len(line.lstrip(" "))
        if indent>8 or indent%2:return False
        text=line.strip()
        if text.startswith("· "):text=text[2:]
        if not (proof_allowed(text) or EXTRA.fullmatch(text)):return False
    return True

def prepare_multi(r):
    meta,reason=inspect_row(r)
    if reason or meta["topic"] not in TOPICS:return None
    try:imports,decls=context(r["header"])
    except ValueError:return None
    stmt=r["formal_theorem"].strip()
    if "\n" in stmt or len(stmt)>500:return None
    m=DECL.fullmatch(stmt)
    if not m:return None
    name,goal=m.groups()
    if not goal or FORBIDDEN.search(goal) or ":" not in goal:return None
    prefix=stmt.rsplit(":=",1)[0].strip()
    full=r["formal_proof"].strip()
    if not full.startswith(prefix):return None
    tail=re.fullmatch(r":=\s*by[ \t]*\n([\s\S]+)",full[len(prefix):].lstrip())
    if not tail:return None
    proof=textwrap.dedent(tail[1]).strip("\n")
    if not allowed(proof) or re.search(r"(?<![\w.])"+re.escape(name)+r"(?![\w.])",proof):return None
    module=hashlib.sha256("\n".join(sorted(set(imports))).encode()).hexdigest()
    return dict(id=r["id"],topic=meta["topic"],partition="dev" if int(module[:8],16)%5==0 else "train",
        header="\n".join(imports+decls),goal=goal,proof=proof,statement_sha256=meta["statement_sha256"],module_group=module,source_name=name)

def lean_source(r,proof):
    if not allowed(proof) or FORBIDDEN.search(r["goal"]) or "\n" in r["goal"]:raise ValueError("restricted proof")
    context(r["header"])
    if re.search(r"(?<![\w.])"+re.escape(r["source_name"])+r"(?![\w.])",proof):raise ValueError("original theorem reference")
    return r["header"]+"\nset_option maxHeartbeats 100000\nset_option maxRecDepth 256\nset_option autoImplicit false\ntheorem rh_multi_checked "+r["goal"]+" := by\n"+"\n".join("  "+x for x in proof.splitlines())+"\n#print axioms rh_multi_checked\n"

def verify(r,proof,cwd,path):
    t=time.monotonic()
    try:code=lean_source(r,proof)
    except ValueError:return dict(status="rejected",seconds=time.monotonic()-t)
    path.write_text(code,encoding="utf-8")
    try:
        p=subprocess.run(["lake","env","lean",str(path)],cwd=cwd,capture_output=True,text=True,timeout=25,check=False)
        log=(p.stdout+p.stderr)[-3000:]
        m=re.search(r"'rh_multi_checked' depends on axioms: \[([^\]]*)\]",log)
        ax_ok="'rh_multi_checked' does not depend on any axioms" in log or bool(m and set(a.strip() for a in m[1].split(",") if a.strip())<=AXIOMS)
        ok=p.returncode==0 and ax_ok and "sorryAx" not in log and "declaration uses 'sorry'" not in log
        return dict(status="verified" if ok else "unverified",seconds=time.monotonic()-t,code_sha256=hashlib.sha256(code.encode()).hexdigest(),log=log)
    except subprocess.TimeoutExpired:return dict(status="timeout",seconds=time.monotonic()-t)

def select(rows,excluded_ids,excluded_statements,protected_groups):
    seen=set(excluded_statements);counts=Counter();out=[]
    for r in sorted(rows,key=lambda x:hashlib.sha256(str(x["id"]).encode()).hexdigest()):
        if r["id"] in excluded_ids or r["statement_sha256"] in seen or r["module_group"] in protected_groups:continue
        k=(r["partition"],r["topic"])
        if counts[k]>=(10 if k[0]=="train" else 4):continue
        counts[k]+=1;seen.add(r["statement_sha256"]);out.append(r)
    return out
def prompt(tok,r):
    msg="Complete the Lean 4 theorem with a complete proof of 2 to 12 short tactic lines. Output only the tactics with correct indentation; no code fences or explanations. Do not use sorry, admit or the original theorem name.\n"+r["header"]+"\ntheorem goal "+r["goal"]+" := by"
    return tok.apply_chat_template([{"role":"user","content":msg}],tokenize=False,add_generation_prompt=True,enable_thinking=False)

def evaluate(model,tok,rows,cwd):
    import torch
    model.eval();generated=[]
    for r in rows:
        ids=tok(prompt(tok,r),return_tensors="pt",add_special_tokens=False).input_ids
        t=time.monotonic()
        if ids.shape[1]>768:generated.append((r,"",True,0,0.0));continue
        with torch.no_grad():seq=model.generate(ids,attention_mask=torch.ones_like(ids),max_new_tokens=256,do_sample=False,pad_token_id=tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id)
        gen=seq[0,ids.shape[1]:];eos=model.generation_config.eos_token_id;eos=[eos] if isinstance(eos,int) else (eos or [])
        cut=len(gen)==256 and int(gen[-1]) not in eos
        generated.append((r,tok.decode(gen,skip_special_tokens=True),cut,len(gen),time.monotonic()-t))
    result=[]
    with tempfile.TemporaryDirectory() as d:
        for r,raw,cut,n,seconds in generated:
            proof=textwrap.dedent(raw).strip("\n")
            v=dict(status="truncated_or_context",seconds=0.0) if cut else verify(r,proof,cwd,Path(d)/"Goal.lean")
            result.append(dict(id=r["id"],topic=r["topic"],response=raw,status=v["status"],tokens=n,generation_seconds=seconds,verification_seconds=v["seconds"],lines=len(proof.splitlines())))
    return dict(total=len(result),verified=sum(r["status"]=="verified" for r in result),status_counts=dict(Counter(r["status"] for r in result)),generation_seconds=sum(r["generation_seconds"] for r in result),verification_seconds=sum(r["verification_seconds"] for r in result),tokens=sum(r["tokens"] for r in result),rows=result)

def main():
    p=argparse.ArgumentParser();p.add_argument("--input",required=True);p.add_argument("--source",required=True);p.add_argument("--adapter",required=True);p.add_argument("--mathlib",required=True);p.add_argument("--out",required=True);a=p.parse_args()
    import pyarrow.parquet as pq
    from .herald_verified import prepare
    path=Path(a.input)
    if path.stat().st_size>100_000_000 or hashlib.sha256(path.read_bytes()).hexdigest()!=DATA_SHA:raise ValueError("source digest")
    folder=Path(a.adapter)
    if hashlib.sha256((folder/"adapter/adapter_model.safetensors").read_bytes()).hexdigest()!=WEIGHT:raise ValueError("weight digest")
    historical=json.loads((folder/"metrics.json").read_text(encoding="utf-8"));oldtrain,olddev=load(a.source)
    f=pq.ParquetFile(path);single=[];multi=[]
    for b in f.iter_batches(batch_size=128,columns=FIELDS):
        for raw in b.to_pylist():
            r=prepare(raw)
            if r:single.append(r)
            r=prepare_multi(raw)
            if r:multi.append(r)
    held=reconstruct(single,oldtrain,olddev,historical)
    excluded={r["id"] for r in oldtrain+olddev}|{r["id"] for r in historical["attempts"]}|TRANSFER_IDS
    stmts={r["statement_sha256"] for r in oldtrain+olddev+single if r["id"] in excluded}
    protected={r["module_group"] for v in held.values() for r in v}
    candidates=select(multi,excluded,stmts,protected)
    accepted={"train":[],"dev":[]};attempts=[]
    with tempfile.TemporaryDirectory() as d:
        for r in candidates:
            v=verify(r,r["proof"],a.mathlib,Path(d)/"Goal.lean")
            attempts.append(dict(id=r["id"],topic=r["topic"],partition=r["partition"],lines=len(r["proof"].splitlines()),**v))
            if v["status"]=="verified":accepted[r["partition"]].append(r)
    out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    train,dev=accepted["train"],accepted["dev"]
    report=dict(candidate_count=len(candidates),verified={k:len(v) for k,v in accepted.items()},topics={k:dict(Counter(r["topic"] for r in v)) for k,v in accepted.items()},attempts=attempts,scope="restricted complete multi-line formal proof, no natural-language certification; public Mathlib may contain original theorem")
    (out/"admission.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k!="attempts"},ensure_ascii=False),flush=True)
    if len(train)<16 or len({r["topic"] for r in train})<4 or len(dev)<5:
        report["status"]="insufficient_verified";(out/"metrics.json").write_text(json.dumps(report,ensure_ascii=False));return
    for k in ("id","statement_sha256","module_group"):
        if {r[k] for r in train}&{r[k] for r in dev}:raise RuntimeError("overlap "+k)
    import torch
    from transformers import AutoModelForCausalLM,AutoTokenizer
    from peft import PeftModel
    torch.manual_seed(42);torch.set_num_threads(2)
    name,rev,arch=BASES["qwen"];kw=dict(revision=rev,trust_remote_code=False)
    tok=AutoTokenizer.from_pretrained(name,**kw);base=AutoModelForCausalLM.from_pretrained(name,torch_dtype=torch.float32,low_cpu_mem_usage=True,**kw)
    if base.config.model_type!=arch:raise ValueError("architecture")
    for k in ("temperature","top_p","top_k"):setattr(base.generation_config,k,None)
    model=PeftModel.from_pretrained(base,folder/"adapter",is_trainable=True)
    fit=[]
    for r in train:
        pre=tok.encode(prompt(tok,r),add_special_tokens=False);target=tok.encode(r["proof"],add_special_tokens=False)+[tok.eos_token_id]
        if len(pre)+len(target)<=1024:fit.append((r,pre,target))
    if len(fit)<16 or len({r["topic"] for r,_,_ in fit})<4:raise RuntimeError("context gate")
    # 回放已准入的旧短证明，避免遗忘；不使用旧开发或迁移作为训练。
    from .herald_adapt import prompt as short_prompt
    for r in oldtrain:
        pre=tok.encode(short_prompt(tok,r),add_special_tokens=False);target=tok.encode(r["proof"],add_special_tokens=False)+[tok.eos_token_id]
        if len(pre)+len(target)<=768:fit.append((r,pre,target))
    before={"multi":evaluate(model,tok,dev,a.mathlib),"old_short":short_evaluate(model,tok,olddev,a.mathlib)}
    params=[v for v in model.parameters() if v.requires_grad];opt=torch.optim.AdamW(params,lr=5e-5)
    random.Random(42).shuffle(fit);model.train();losses=[];start=time.monotonic()
    for i,(_,pre,target) in enumerate(fit):
        ids=torch.tensor([pre+target]);labels=torch.tensor([[-100]*len(pre)+target])
        opt.zero_grad(set_to_none=True);loss=model(input_ids=ids,labels=labels,use_cache=False).loss
        if not torch.isfinite(loss):raise RuntimeError("nonfinite")
        loss.backward();torch.nn.utils.clip_grad_norm_(params,1.0);opt.step();losses.append(float(loss.detach()))
        if (i+1)%16==0:print(json.dumps(dict(step=i+1,loss=losses[-1])),flush=True)
    seconds=time.monotonic()-start;after={"multi":evaluate(model,tok,dev,a.mathlib),"old_short":short_evaluate(model,tok,olddev,a.mathlib)}
    model.save_pretrained(out/"adapter",safe_serialization=True)
    report.update(status="completed",steps=len(losses),fit_ids=[r["id"] for r,_,_ in fit],training_seconds=seconds,losses=losses,parent_weight_sha256=WEIGHT,weight_sha256=hashlib.sha256((out/"adapter/adapter_model.safetensors").read_bytes()).hexdigest(),before=before,after=after)
    (out/"metrics.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({**{k:v for k,v in report.items() if k not in ("attempts","fit_ids","losses","before","after")},"before":{k:{x:y for x,y in v.items() if x!="rows"} for k,v in before.items()},"after":{k:{x:y for x,y in v.items() if x!="rows"} for k,v in after.items()}},ensure_ascii=False),flush=True)
if __name__=="__main__":main()
