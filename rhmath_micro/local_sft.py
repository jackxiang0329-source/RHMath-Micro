"""经明确逐题审阅的自有数学题解：固定Git快照导出及离线LoRA，不上传数据。"""
import argparse,hashlib,json,re,unicodedata
from pathlib import Path
from .knowledge_index import git,local_dir,DENY
from .reasoning_curriculum import generate
from .compare import BASES

def sha(raw):return hashlib.sha256(raw).hexdigest()
def norm(text):return " ".join(unicodedata.normalize("NFC",text).split())
def private_path(path):
    p=Path(path).expanduser().resolve()
    if p==local_dir() or not p.is_relative_to(local_dir()) or any((a/".git").exists() for a in (p,*p.parents)):
        raise ValueError("private output must remain under ~/.rhmath-micro outside Git")
    return p

def pointer(obj,p):
    if not isinstance(p,str) or not p.startswith("/") or len(p)>512:raise ValueError("explicit JSON pointer")
    for k in p[1:].split("/"):
        if re.search(r"~(?![01])",k):raise ValueError("invalid pointer escape")
        k=k.replace("~1","/").replace("~0","~")
        if isinstance(obj,list) and re.fullmatch(r"0|[1-9]\d{0,5}",k):obj=obj[int(k)]
        elif isinstance(obj,dict):obj=obj[k]
        else:raise ValueError("invalid pointer")
    return obj

def build(entries,output,excluded_questions=()):
    if not isinstance(entries,list) or not 1<=len(entries)<=5000:raise ValueError("entry count")
    out=private_path(output)
    if out.exists():raise ValueError("choose new output")
    seen={sha(norm(q).encode()) for q in excluded_questions}
    # 公开推理开发集与旧规划评测都明确排除；近似污染仍须人工审核。
    from .academic_planner import CASES,NEGATIVE
    from .planner_transfer import TRANSFER,TRANSFER_NEG
    heldout=[r["question"] for r in generate("dev",2,20261208)]+[r[1] for r in (*CASES,*NEGATIVE,*TRANSFER,*TRANSFER_NEG)]
    seen|={sha(norm(q).encode()) for q in heldout}
    result=[];blobs={};bytes_used=0
    required={"root","revision","path","pointer","question_field","solution_field","reviewed_sha256","rights_reviewed","math_reviewed","partition"}
    for e in entries:
        if not isinstance(e,dict) or set(e)!=required or e["rights_reviewed"] is not True or e["math_reviewed"] is not True or e["partition"]!="train":
            raise ValueError("explicit training rights and mathematical review required")
        root=Path(e["root"]).expanduser().resolve();rev=e["revision"];path=e["path"]
        if Path(git(root,"rev-parse","--show-toplevel").decode().strip()).resolve()!=root:raise ValueError("source root")
        if not isinstance(rev,str) or not re.fullmatch(r"[0-9a-f]{40}",rev) or git(root,"rev-parse",rev+"^{commit}").decode().strip()!=rev:raise ValueError("pin source commit")
        if not isinstance(path,str) or not path.endswith(".json") or DENY.search(path) or "\\" in path or any(x in ("",".","..") for x in path.split("/")):raise ValueError("source path not allowed")
        source=(str(root),rev,path)
        if source not in blobs:
            items=git(root,"ls-tree","-z",rev,"--",path).split(b"\0")
            items=[i for i in items if i]
            if len(items)!=1:raise ValueError("exact source blob required")
            meta,name=items[0].split(b"\t",1);mode,kind,blob=meta.decode().split()
            if name.decode()!=path or mode not in ("100644","100755") or kind!="blob":raise ValueError("unsafe source")
            size=int(git(root,"cat-file","-s",blob))
            if not 0<size<=2_000_000 or bytes_used+size>50_000_000:raise ValueError("source budget")
            raw=git(root,"cat-file","blob",blob);bytes_used+=len(raw)
            blobs[source]=(json.loads(raw),sha(raw))
        data,blob_sha=blobs[source]
        obj=pointer(data,e["pointer"])
        if not isinstance(obj,dict):raise ValueError("record object")
        if any(not isinstance(e[k],str) or not e[k] for k in ("question_field","solution_field")):raise ValueError("field names")
        q=obj[e["question_field"]];a=obj[e["solution_field"]]
        if not isinstance(q,str) or not isinstance(a,str) or not 10<=len(q)<=6000 or not 30<=len(a)<=12000:raise ValueError("invalid pair")
        pair_hash=sha(json.dumps([q,a],ensure_ascii=False,separators=(",",":")).encode())
        if pair_hash!=e["reviewed_sha256"]:raise ValueError("review hash mismatch")
        k=sha(norm(q).encode())
        if k in seen:continue
        seen.add(k)
        result.append(dict(question=q,solution=a,question_sha256=k,pair_sha256=pair_hash,revision=rev,path=path,pointer=e["pointer"],blob_sha256=blob_sha,review_status="human_attested_not_machine_proved"))
    if not result:raise ValueError("no accepted training records")
    out.parent.mkdir(parents=True,exist_ok=True)
    raw="".join(json.dumps(r,ensure_ascii=False)+"\n" for r in result).encode()
    with out.open("xb") as f:f.write(raw)
    return dict(records=len(result),sha256=sha(raw),scope="private human-reviewed pairs; exact dedup only, no automatic proof certification")

def train(corpus,expected_sha,output,steps):
    import torch
    from transformers import AutoTokenizer,AutoModelForCausalLM
    from peft import LoraConfig,get_peft_model
    path=private_path(corpus);out=private_path(output)
    if out.exists() or not 1<=steps<=512 or path.stat().st_size>50_000_000:raise ValueError("training budget")
    raw=path.read_bytes()
    if sha(raw)!=expected_sha:raise ValueError("corpus digest mismatch")
    rows=[json.loads(line) for line in raw.decode().splitlines() if line.strip()]
    if not rows or len(rows)>5000:raise ValueError("corpus size")
    for r in rows:
        if r.get("review_status")!="human_attested_not_machine_proved" or sha(json.dumps([r["question"],r["solution"]],ensure_ascii=False,separators=(",",":")).encode())!=r["pair_sha256"]:raise ValueError("record review mismatch")
    name,rev,arch=BASES["qwen"];kw=dict(revision=rev,trust_remote_code=False,local_files_only=True)
    torch.manual_seed(42);torch.set_num_threads(2)
    tok=AutoTokenizer.from_pretrained(name,**kw)
    base=AutoModelForCausalLM.from_pretrained(name,torch_dtype=torch.float32,low_cpu_mem_usage=True,**kw)
    if base.config.model_type!=arch:raise ValueError("architecture")
    model=get_peft_model(base,LoraConfig(task_type="CAUSAL_LM",r=8,lora_alpha=16,lora_dropout=0,target_modules=["q_proj","v_proj"]))
    params=[v for v in model.parameters() if v.requires_grad];opt=torch.optim.AdamW(params,lr=2e-4);model.train();losses=[]
    import random,time
    rng=random.Random(42);rng.shuffle(rows);start=time.monotonic()
    accepted=[]
    for r in rows:
        prompt=tok.apply_chat_template([{"role":"user","content":r["question"]}],tokenize=False,add_generation_prompt=True,enable_thinking=False)
        prefix=tok.encode(prompt,add_special_tokens=False);target=tok.encode(r["solution"],add_special_tokens=False)+[tok.eos_token_id]
        if len(prefix)+len(target)<=1024:accepted.append((prefix,target))
    if not accepted:raise ValueError("no samples fit context, no truncation")
    for i in range(steps):
        prefix,target=accepted[i%len(accepted)]
        ids=torch.tensor([prefix+target]);labels=torch.tensor([[-100]*len(prefix)+target])
        opt.zero_grad(set_to_none=True);loss=model(input_ids=ids,labels=labels,use_cache=False).loss
        if not torch.isfinite(loss):raise RuntimeError("nonfinite loss")
        loss.backward();torch.nn.utils.clip_grad_norm_(params,1.0);opt.step();losses.append(float(loss.detach()))
    out.mkdir(parents=True,exist_ok=False);model.save_pretrained(out/"adapter",safe_serialization=True)
    report=dict(records=len(rows),fit_context=len(accepted),steps=steps,seconds=time.monotonic()-start,losses=losses,corpus_sha256=expected_sha,adapter_sha256=sha((out/"adapter/adapter_model.safetensors").read_bytes()),scope="private local SFT, no heldout accuracy measured")
    (out/"metrics.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    # 终端只报告统计，不打印任何私有题目、答案或推导。
    return {k:v for k,v in report.items() if k!="losses"}

def main():
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest="cmd",required=True)
    b=sub.add_parser("build");b.add_argument("--manifest",required=True);b.add_argument("--out",required=True)
    t=sub.add_parser("train");t.add_argument("--corpus",required=True);t.add_argument("--sha256",required=True);t.add_argument("--out",required=True);t.add_argument("--steps",type=int,default=128)
    a=p.parse_args()
    result=build(json.loads(private_path(a.manifest).read_text(encoding="utf-8")),a.out) if a.cmd=="build" else train(a.corpus,a.sha256,a.out,a.steps)
    print(json.dumps(result,ensure_ascii=False))
if __name__=="__main__":main()
