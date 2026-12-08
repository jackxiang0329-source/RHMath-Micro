"""CPU 真实训练，输出可审计指标与独立权重。"""
import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import random
import time
import torch
from torch.nn import functional as F
from .data import generate, batch
from .model import Micro, Config

@torch.no_grad()
def evaluate(model, rows, batch_size=32):
    model.eval()
    by_op = {}
    total_loss = total_tokens = correct = 0
    for i in range(0,len(rows),batch_size):
        x,y = batch(rows[i:i+batch_size],model.cfg.context)
        logits = model(x)
        total_loss += float(F.cross_entropy(logits.flatten(0,1),y.flatten(),reduction="sum"))
        total_tokens += int((y!=-100).sum())
    for prompt, answer, op, _ in rows:
        hit = int(model.answer(prompt)==answer)
        correct += hit
        counts = by_op.setdefault(op,{"correct":0,"total":0})
        counts["correct"] += hit
        counts["total"] += 1
    return {"loss":total_loss/total_tokens,"correct":correct,"total":len(rows),
            "accuracy":correct/len(rows),"by_operation":by_op}

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--smoke",action="store_true")
    p.add_argument("--steps",type=int)
    p.add_argument("--seed",type=int,default=42)
    p.add_argument("--threads",type=int,default=2)
    p.add_argument("--out",default="artifacts")
    args = p.parse_args()
    steps = args.steps if args.steps is not None else (30 if args.smoke else 1000)
    if steps < 1 or args.threads < 1:
        p.error("steps and threads must be positive")
    torch.set_num_threads(args.threads)
    torch.manual_seed(args.seed)
    torch.use_deterministic_algorithms(True)
    rng = random.Random(args.seed)
    cfg = Config(width=64,heads=4,layers=2) if args.smoke else Config()
    n, n_eval, bs = (512,64,16) if args.smoke else (20000,256,16)
    train = generate("train",n,args.seed)
    val = generate("val",n_eval,args.seed)
    test = generate("test",n_eval,20261208)
    model = Micro(cfg)
    opt = torch.optim.AdamW(model.parameters(),lr=3e-4)
    initial = evaluate(model,val)
    start = time.perf_counter()
    losses=[]
    model.train()
    for _ in range(steps):
        x,y = batch(rng.sample(train,bs),cfg.context)
        opt.zero_grad(set_to_none=True)
        logits = model(x)
        loss = F.cross_entropy(logits.flatten(0,1),y.flatten())
        if not torch.isfinite(loss):
            raise RuntimeError("non-finite loss")
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(),1.0)
        opt.step()
        losses.append(float(loss.detach()))
    elapsed = time.perf_counter()-start
    final = evaluate(model,val)
    # 测试集仅用于一次最终报告，不用于选参。
    test_metrics = evaluate(model,test)
    out = Path(args.out)
    out.mkdir(parents=True,exist_ok=True)
    weights = out/"model.pt"
    torch.save({"config":asdict(cfg),"model":model.state_dict()},weights)
    report = {"config":asdict(cfg),"seed":args.seed,"steps":steps,"threads":args.threads,
        "torch":torch.__version__,"parameters":sum(v.numel() for v in model.parameters()),
        "train_examples":n,"examples_seen":steps*bs,"initial_validation":initial,
        "final_validation":final,"test":test_metrics,"training_seconds":elapsed,
        "train_loss_first":losses[0],"train_loss_last":losses[-1],
        "train_losses":losses,"checkpoint_bytes":weights.stat().st_size,
        "checkpoint_sha256":hashlib.sha256(weights.read_bytes()).hexdigest(),
        "scope":"synthetic integer arithmetic and linear equations; no external model"}
    try:
        import resource
        report["peak_rss_platform_units"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    except ImportError:
        report["peak_rss_platform_units"]=None
    (out/"metrics.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k!="train_losses"},indent=2))

if __name__=="__main__":
    main()
