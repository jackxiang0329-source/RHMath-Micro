"""数学训练收益门槛：退化拒绝；开发候选不等于正式晋级。"""
import math
import hashlib
import json
from pathlib import Path

def assess_gain(before, after, expected_keys):
    keys=list(expected_keys)
    if not keys or len(set(keys))!=len(keys):raise ValueError("invalid evaluation keys")
    def index(rows):
        result={}
        for r in rows:
            k=r["key"]
            if k in result or type(r["correct"]) is not bool or type(r["complete"]) is not bool:
                raise ValueError("duplicate or invalid result")
            if r["correct"] and not r["complete"]:raise ValueError("incomplete cannot score correct")
            if not isinstance(r["domain"],str) or not r["domain"] or not math.isfinite(r["seconds"]) or r["seconds"]<0:
                raise ValueError("invalid evaluation metadata")
            result[k]=r
        return result
    a,b=index(before),index(after)
    if set(a)!=set(keys) or set(b)!=set(keys):
        return dict(decision="incomplete",promotion="not_approved",expected=len(keys),before=len(a),after=len(b))
    if any(a[k]["domain"]!=b[k]["domain"] for k in keys):raise ValueError("domain mismatch")
    groups={}
    for k in keys:groups.setdefault(a[k]["domain"],[]).append(k)
    def stats(ks):
        return dict(total=len(ks),before_correct=sum(a[k]["correct"] for k in ks),after_correct=sum(b[k]["correct"] for k in ks),
            gained=sum(not a[k]["correct"] and b[k]["correct"] for k in ks),lost=sum(a[k]["correct"] and not b[k]["correct"] for k in ks),
            before_incomplete=sum(not a[k]["complete"] for k in ks),after_incomplete=sum(not b[k]["complete"] for k in ks),
            before_seconds=sum(a[k]["seconds"] for k in ks),after_seconds=sum(b[k]["seconds"] for k in ks))
    domains={d:stats(ks) for d,ks in groups.items()};total=stats(keys)
    reasons=[]
    for d,v in domains.items():
        if v["lost"]:reasons.append(d+":previously_correct_lost")
        if any(a[k]["complete"] and not b[k]["complete"] for k in groups[d]):reasons.append(d+":newly_incomplete")
    if reasons:decision="reject_regression"
    elif total["gained"]>0:decision="development_candidate"
    elif total["before_correct"]>0 and total["before_seconds"]>0 and total["after_seconds"]<=0.9*total["before_seconds"]:decision="speed_candidate"
    else:decision="no_demonstrated_gain"
    return dict(decision=decision,promotion="not_approved",reasons=reasons,total=total,domains=domains,
        scope="development only; independent unseen evaluation and proof review required before promotion")

def checked_stage(manifest, adapter=None):
    """仅完整会话及非退化开发候选可进入人工独立复核。"""
    m=Path(manifest).expanduser().resolve()
    if m.name!="metrics.json":raise ValueError("expected stage metrics.json")
    if adapter is not None and Path(adapter).expanduser().resolve()!=(m.parent/"adapter").resolve():
        raise ValueError("adapter must belong to evaluated stage")
    stage=json.loads(m.read_text(encoding="utf-8"))
    run=m.parent.parent
    report=json.loads((run/"metrics.json").read_text(encoding="utf-8"))
    config=json.loads((run/"manifest.json").read_text(encoding="utf-8"))
    if report.get("status")!="completed_development" or report.get("latest_stage")!=m.parent.name:
        raise ValueError("not a completed evaluated final stage")
    if stage.get("weight_sha256")!=report.get("weight_sha256") or stage.get("base")!=config.get("base") or stage.get("base_revision")!=config.get("base_revision"):
        raise ValueError("stage/run identity mismatch")
    if report.get("steps")!=stage.get("steps") or report.get("steps")!=config.get("settings",{}).get("steps") or type(stage.get("steps")) is not int or stage["steps"]<=0 or m.parent.name!="stage-%04d"%stage["steps"]:
        raise ValueError("stage update count mismatch")
    if report.get("target_tokens")!=stage.get("target_tokens") or type(stage.get("target_tokens")) is not int or stage["target_tokens"]<=0:
        raise ValueError("stage token count mismatch")
    if report.get("stop_reason") is not None:raise ValueError("stopped stage cannot be inherited")
    w=m.parent/"adapter"/"adapter_model.safetensors"
    if not w.is_file() or w.is_symlink() or not 0<w.stat().st_size<=200_000_000 or hashlib.sha256(w.read_bytes()).hexdigest()!=stage.get("weight_sha256"):
        raise ValueError("stage weight digest mismatch")
    gate=assess_gain(report["before"],report["after"],config["dev_keys"])
    if gate["decision"] not in ("development_candidate","speed_candidate"):
        raise ValueError("no eligible development gain: "+gate["decision"])
    return gate
