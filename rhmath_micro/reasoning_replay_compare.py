"""仅对完整且基线文本一致的回放对照作描述性比较。"""
import argparse,json
from pathlib import Path
from .reasoning_replay_data import curriculum,schedule
from .training_gain import assess_gain

def compare(control, replay):
    groups=curriculum()
    keys=[c.key for n in ("target_dev","retention","new_family") for c in groups[n]]
    manifests=[];befores=[];reports=[]
    for name,folder in (("target_only",control),("replay",replay)):
        m=json.loads((folder/"manifest.json").read_text(encoding="utf-8"))
        r=json.loads((folder/"metrics.json").read_text(encoding="utf-8"))
        if r.get("status")!="evaluated_development" or r.get("steps")!=12:
            return dict(status="incomplete",arm=name,promotion="not_approved")
        if m["arm"]!=name or m["schedule"]!=[c.key for c in schedule(groups,name)] or m["evaluation_keys"]!=keys:
            raise ValueError("manifest mismatch")
        b=json.loads((folder/"before.json").read_text(encoding="utf-8"))
        a=json.loads((folder/"after.json").read_text(encoding="utf-8"))
        gate=assess_gain(b,a,keys)
        if gate!=r["gate"]:raise ValueError("gate mismatch")
        manifests.append({k:v for k,v in m.items() if k not in ("arm","schedule")})
        befores.append({x["key"]:(x["response"],x["correct"],x["complete"]) for x in b})
        reports.append(r)
    if manifests[0]!=manifests[1] or befores[0]!=befores[1]:
        return dict(status="baseline_or_config_mismatch",promotion="not_approved")
    return dict(status="paired_descriptive",promotion="not_approved",
        arms={r["arm"]:dict(gate=r["gate"]["decision"],total=r["gate"]["total"],groups=r["groups"],target_tokens=r["target_tokens"],
                           training_seconds=r["train_seconds"],peak_rss_kib_linux=r["peak_rss_kib_linux"]) for r in reports},
        scope="same update count, not equal supervised tokens; separate hosted runners; no causal speed claim, not blind or proof certified")

def main():
    p=argparse.ArgumentParser();p.add_argument("--control",type=Path,required=True);p.add_argument("--replay",type=Path,required=True);p.add_argument("--out",type=Path,required=True)
    a=p.parse_args();report=compare(a.control,a.replay);a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8");print(json.dumps(report,ensure_ascii=False),flush=True)
    if report["status"]!="paired_descriptive":raise SystemExit(2)
if __name__=="__main__":main()
