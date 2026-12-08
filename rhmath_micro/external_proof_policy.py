"""固定目标特征选择策略；同一未运行过的分层公开开发子集作对照。"""
import argparse,json,tempfile,re
from pathlib import Path
from .external_proof_audit import inspect
from .external_proof_search import IDS,source
from .external_proof_diagnostics import STRATEGIES,execute

def branches(statement):
    # 只从固定策略中选择，不拼接题面里的任意 tactic。
    opts=[]
    if any(k in statement for k in ("Continuous","Lipschitz","Differentiable","Measurable","ContDiff")):
        opts+=["constructor <;> fun_prop","constructor <;> exact?","fun_prop"]
    if "∧" in statement:opts+=["constructor <;> exact?","constructor <;> solve_by_elim"]
    if "∀" in statement or "→" in statement:opts+=["intros <;> exact?","intros <;> solve_by_elim"]
    opts+=["exact?","solve_by_elim","positivity","norm_num","linarith","ring","aesop"]
    return list(dict.fromkeys(opts))

def strategy(statement):
    return "first | "+" | ".join("("+x+" <;> done)" for x in branches(statement))

def select(rows):
    groups={}
    for r in sorted(rows,key=lambda x:x["id"]):
        if r["id"] in IDS:continue
        try:source(r)
        except ValueError:continue
        groups.setdefault((r["split"],r["topic"]),r)
    if not groups:raise ValueError("no eligible strata")
    return [groups[k] for k in sorted(groups)]

def run(raw,cwd):
    inspect(raw)
    rows=[json.loads(line) for line in raw.decode().splitlines() if line.strip()]
    selected=select(rows);results=[]
    all_strata={(r["split"],r["topic"]) for r in rows}
    chosen_strata={(r["split"],r["topic"]) for r in selected}
    excluded_strata=sorted(all_strata-chosen_strata)
    if len(selected)!=10 or len(excluded_strata)!=2:raise ValueError("frozen eligible strata changed")
    print(json.dumps(dict(selected_ids=[r["id"] for r in selected],excluded_strata=excluded_strata),ensure_ascii=False),flush=True)
    with tempfile.TemporaryDirectory(prefix="rhmath-proof-policy-") as d:
        path=Path(d)/"Goal.lean"
        for n,r in enumerate(selected):
            name,code=source(r)
            old="  "+STRATEGIES["baseline"]+"\n"
            if code.count(old)!=1:raise RuntimeError("source mismatch")
            row=dict(id=r["id"],split=r["split"],topic=r["topic"])
            tactics={"decompose":STRATEGIES["decompose"],"policy":strategy(r["formal_statement"])}
            # 交替运行顺序，减轻缓存顺序偏差；相同 wall-clock 与 heartbeats。
            for mode in (("decompose","policy") if n%2==0 else ("policy","decompose")):
                updated=code.replace(old,"  "+tactics[mode]+"\n")
                record=execute(updated,name,path,cwd,timeout=30)
                row[mode]=record
            results.append(row)
            print(json.dumps(row,ensure_ascii=False),flush=True)
    metrics={}
    for mode in ("decompose","policy"):
        metrics[mode]={}
        for split in ("level1","level2","all"):
            a=[r[mode] for r in results if split=="all" or r["split"]==split]
            metrics[mode][split]=dict(total=len(a),verified=sum(r["status"]=="verified" for r in a),timeout=sum(r["status"]=="timeout" for r in a),seconds=sum(r["seconds"] for r in a))
    return dict(metrics=metrics,excluded_strata=excluded_strata,ids=[r["id"] for r in results],rows=results,scope="new public stratified development subset, fixed heuristic vs fixed decomposition; not neural or secret test")

def main():
    p=argparse.ArgumentParser();p.add_argument("--input",required=True);p.add_argument("--mathlib",required=True);p.add_argument("--out",required=True);a=p.parse_args()
    r=run(Path(a.input).read_bytes(),a.mathlib)
    out=Path(a.out);out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({k:v for k,v in r.items() if k!="rows"},ensure_ascii=False))
if __name__=="__main__":main()
