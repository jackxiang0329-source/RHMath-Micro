"""从 Lean 实测标签训练小型策略网络；不执行用户或模型产生的源代码。"""
import argparse
import hashlib
import json
import re
from pathlib import Path
import subprocess
import tempfile
import time
from .proof_search import TASKS, STRATEGIES, DEFAULT_ORDER, source

# 固定的开发实验训练陈述；不使用既有 12 个评测陈述。
# 这些家族与评测有相似数学结构，故不是严格域外泛化。
def training_goals():
    rows=[]
    def add(family,goal):
        rows.append(dict(id=f"T{len(rows)+1:03d}",family=family,goal=goal))
    for k in (4,8,11):
        add("linear",f"(a b : Int) (h : a ≤ b) : {k}*a+1 ≤ {k}*b+1")
        add("linear",f"(a b : Nat) (h : a+{k}=b+{k}) : a=b")
        add("witness",f"(a b : Int) : ∃ k : Int, {k}*a+{k}*b = {k}*k")
        add("divides",f"(a b : Int) : {k} ∣ {k}*a+{k}*b")
    add("product","(a b : Int) (ha : 0 ≤ a) (hb : 0 ≤ b) : 0 ≤ a*b+1")
    add("product","(a b : Int) (ha : 0 ≤ a) (hb : 0 ≤ b) : 0 ≤ b*a")
    add("commute","(a b : Int) : b*a = a*b")
    add("commute","(a b : Nat) : b+a=a+b")
    add("distribute","(a b c : Int) : a*(c+b) = a*c+a*b")
    add("distribute","(a b c : Int) : (b+a)*c = b*c+a*c")
    add("list","(xs : List Nat) : xs ++ [] = xs")
    add("list","(xs : List Int) : [] ++ xs = xs")
    add("identity","(a : Int) : a+0=a")
    add("identity","(a : Nat) : a*1=a")
    add("order","(a b c : Int) (h1 : a ≤ b) (h2 : b ≤ c) : a+1 ≤ c+1")
    add("order","(a b c : Nat) (h1 : a ≤ b) (h2 : b ≤ c) : a ≤ c")
    assert len({x["goal"] for x in rows})==len(rows)
    overlap={x["goal"] for x in rows}&{v[1] for v in TASKS.values()}
    if overlap: raise ValueError(f"train/dev exact overlap: {sorted(overlap)}")
    return rows

def verify_all(rows,lean="lean"):
    """批量独立 theorem；失败声明可能产生 sorryAx，必须逐声明审计。"""
    # 为避免失败声明污染后续证明，每个候选独立进程。
    result=[]
    with tempfile.TemporaryDirectory(prefix="rhmath-labels-") as d:
        path=Path(d)/"Candidate.lean"
        for row in rows:
            labels=[];audits=[]
            for sid in DEFAULT_ORDER:
                code="import Lean\nset_option maxHeartbeats 200000\n"+f"theorem checked_goal {row['goal']} := by\n  {STRATEGIES[sid]}\n#print axioms checked_goal\n"
                path.write_text(code,encoding="utf-8")
                try:
                    proc=subprocess.run([lean,str(path)],capture_output=True,text=True,timeout=8,check=False)
                    log=(proc.stdout+proc.stderr)[-4000:]
                    # Only ordinary Lean core axioms permitted, not merely a substring check.
                    m=re.search(r"'checked_goal' depends on axioms: \[([^\]]*)\]",log)
                    allowed=m is not None and set(s.strip() for s in m[1].split(",") if s.strip())<={"propext","Quot.sound","Classical.choice"}
                    no_axioms="'checked_goal' does not depend on any axioms" in log
                    ok=proc.returncode==0 and (allowed or no_axioms) and "sorryAx" not in log
                    status=proc.returncode
                except subprocess.TimeoutExpired:
                    ok=False;status=None;log="timeout"
                labels.append(int(ok));audits.append(dict(strategy=sid,verified=bool(ok),returncode=status,
                    sha256=hashlib.sha256(code.encode()).hexdigest(),log=log))
            result.append(dict(row,labels=labels,audit=audits))
    return result

def features(goal,dim=512):
    # 固定 hash 词袋，不学习评测词表，不使用答案或题型标签。
    vec=[0.0]*dim
    tokens=re.findall(r"[A-Za-z_]+|\d+|[^\s]",goal)
    tokens=["#" if t.isdigit() else t for t in tokens]
    for n in (1,2,3):
        for i in range(len(tokens)-n+1):
            s=" ".join(tokens[i:i+n])
            j=int.from_bytes(hashlib.blake2b(s.encode(),digest_size=8).digest(),"little")%dim
            vec[j]+=1
    norm=max(1.,sum(x*x for x in vec)**0.5)
    return [x/norm for x in vec]

def metrics(rows,orders,budget):
    hits=attempts=0
    for r,order in zip(rows,orders):
        for i in order[:budget]:
            attempts+=1
            if r["labels"][i]:
                hits+=1;break
    return dict(total=len(rows),verified=hits,attempts=attempts,budget=budget)

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",default="artifacts/tiny-proof")
    p.add_argument("--epochs",type=int,default=160);a=p.parse_args()
    if not 1<=a.epochs<=500:p.error("invalid training budget")
    import torch
    from torch import nn
    torch.set_num_threads(2);torch.manual_seed(42)
    out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    tr=verify_all(training_goals())
    dev=verify_all([dict(id=k,family=v[0],goal=v[1]) for k,v in TASKS.items()])
    if not any(any(r["labels"]) for r in tr):raise RuntimeError("no kernel verified training labels")
    # Include unsolved rows; no cherry-picking.
    X=torch.tensor([features(r["goal"]) for r in tr]);Y=torch.tensor([r["labels"] for r in tr],dtype=torch.float32)
    model=nn.Sequential(nn.Linear(512,48),nn.ReLU(),nn.Linear(48,len(DEFAULT_ORDER)))
    opt=torch.optim.AdamW(model.parameters(),lr=0.01,weight_decay=0.01)
    losses=[];start=time.monotonic()
    for _ in range(a.epochs):
        opt.zero_grad(set_to_none=True)
        loss=nn.functional.binary_cross_entropy_with_logits(model(X),Y)
        if not torch.isfinite(loss):raise RuntimeError("non-finite training loss")
        loss.backward();opt.step();losses.append(float(loss.detach()))
    elapsed=time.monotonic()-start
    model.eval()
    with torch.no_grad():scores=model(torch.tensor([features(r["goal"]) for r in dev])).tolist()
    order=list(range(len(DEFAULT_ORDER)))
    counts=Y.sum(0).tolist()
    frequency=sorted(order,key=lambda i:(-counts[i],i))
    ranked=[sorted(order,key=lambda i:(-score[i],i)) for score in scores]
    result={str(k):dict(fixed=metrics(dev,[order]*len(dev),k),frequency=metrics(dev,[frequency]*len(dev),k),
        learned=metrics(dev,ranked,k)) for k in (1,3,5,10)}
    w=out/"policy.pt";torch.save(model.state_dict(),w)
    restored=nn.Sequential(nn.Linear(512,48),nn.ReLU(),nn.Linear(48,len(DEFAULT_ORDER)))
    restored.load_state_dict(torch.load(w,weights_only=True));restored.eval()
    with torch.no_grad():
        assert torch.equal(model(X),restored(X))
    report=dict(train_goals=len(tr),dev_goals=len(dev),kernel_checks=(len(tr)+len(dev))*len(DEFAULT_ORDER),
        train_verified_labels=sum(sum(r["labels"]) for r in tr),dev_verified_labels=sum(sum(r["labels"]) for r in dev),
        parameters=sum(x.numel() for x in model.parameters()),seed=42,epochs=a.epochs,
        initial_loss=losses[0],final_loss=losses[-1],training_seconds=elapsed,results=result,
        weight_bytes=w.stat().st_size,weight_sha256=hashlib.sha256(w.read_bytes()).hexdigest(),reload_matches=True,
        scope="small task-specific proof strategy classifier; Lean-verified labels; related development tasks, not blind or general proof generation")
    (out/"labels.json").write_text(json.dumps(dict(train=tr,dev=dev),ensure_ascii=False,indent=2),encoding="utf-8")
    (out/"metrics.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(report,ensure_ascii=False))
if __name__=="__main__":main()
