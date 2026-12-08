"""短证明消融归档复算；对不完整、错题或基线不一致的比较拒绝归因。"""
import argparse,hashlib,json
from pathlib import Path
from dataclasses import asdict
from .short_reasoning_data import dataset
from .reasoning_repair import score_response,summarise,write
from .training_gain import assess_gain

def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding="utf-8"))

def checked(folder,arm):
    train,dev,transfer=dataset();cases=dev+transfer;index={c.key:c for c in cases};keys=list(index)
    m=read(folder/"manifest.json");r=read(folder/"metrics.json")
    if r.get("status")!="evaluated_development" or r.get("steps")!=len(train):return None
    if r.get("promotion")!="not_approved" or m["arm"]!=arm or r["arm"]!=arm or m["keys"]!=keys or m["steps"]!=len(train):
        raise ValueError("report identity")
    expected=dict(train=[dict(case=asdict(x["case"]),compact=x["compact"]) for x in train],
        dev=[asdict(c) for c in dev],transfer=[asdict(c) for c in transfer])
    for k,rows in expected.items():
        p=folder/(k+".json")
        if read(p)!=rows or digest(p)!=m["data_sha256"][k]:raise ValueError("data identity")
    stage=folder/r["latest_stage"]
    if stage.name!="stage-%04d"%len(train):raise ValueError("final stage")
    w=stage/"adapter/adapter_model.safetensors"
    if not w.is_file() or w.is_symlink() or not 0<w.stat().st_size<=200_000_000 or digest(w)!=r["weight_sha256"]:raise ValueError("weight digest")
    steps=read(stage/"steps.json");sm=read(stage/"metrics.json")
    if [x["key"] for x in steps]!=[x["case"].key for x in train] or sum(x["tokens"] for x in steps)!=r["target_tokens"] or r["target_tokens"]!=m["planned_tokens"][arm]:
        raise ValueError("actual updates mismatch")
    if any(sm.get(k)!=r.get(k) for k in ("steps","weight_sha256","target_tokens")):raise ValueError("stage mismatch")
    before=read(folder/"before.json");after=read(folder/"after.json")
    for rows in (before,after):
        if [x["key"] for x in rows]!=keys:raise ValueError("evaluation keys")
        for x in rows:
            c=index[x["key"]]
            if x["domain"]!=c.level or x["family"]!=c.family:raise ValueError("evaluation domain")
            score=score_response(x["response"],x["complete"],c.answer)
            if any(x[k]!=v for k,v in score.items()):raise ValueError("evaluation score mismatch")
    if assess_gain(before,after,keys)!=r["gate"] or summarise(before)!=r["before"] or summarise(after)!=r["after"]:raise ValueError("metric mismatch")
    return m,r,before,after

def compare(full,concise):
    a=checked(full,"full");b=checked(concise,"concise")
    if a is None or b is None:return dict(status="incomplete",promotion="not_approved")
    am,ar,ab,aa=a;bm,br,bb,ba=b
    if {k:v for k,v in am.items() if k!="arm"}!={k:v for k,v in bm.items() if k!="arm"}:
        return dict(status="configuration_mismatch",promotion="not_approved")
    if [(x["key"],x["response"],x["complete"]) for x in ab]!=[(x["key"],x["response"],x["complete"]) for x in bb]:
        return dict(status="baseline_mismatch",promotion="not_approved")
    keys=am["keys"]
    gate=assess_gain(aa,ba,keys)
    lost=[x["key"] for x,y in zip(aa,ba) if x["answer_correct"] and not y["answer_correct"]]
    if lost:gate["decision"]="reject_regression";gate["reasons"].append("answer_only_correctness_lost")
    def stats(r,rows):
        s=summarise(rows)
        return dict(**s,correct_per_minute=60*s["correct"]/s["seconds"] if s["seconds"] else None,
            supervised_tokens=r["target_tokens"],training_seconds=r["training_seconds"],weight_sha256=r["weight_sha256"],
            peak_rss_kib_linux=r["peak_rss_kib_linux"])
    return dict(status="paired_descriptive",promotion="not_approved",gate=gate,answer_only_lost=lost,
        full=stats(ar,aa),concise=stats(br,ba),full_training_gate=ar["gate"],concise_training_gate=br["gate"],
        scope="identical baseline texts; different supervised token counts and hosted machines; descriptive latency, not causal speed or proof certification")

def main():
    p=argparse.ArgumentParser();p.add_argument("--full",type=Path,required=True);p.add_argument("--concise",type=Path,required=True);p.add_argument("--out",type=Path,required=True)
    a=p.parse_args();r=compare(a.full,a.concise);a.out.parent.mkdir(parents=True,exist_ok=True);write(a.out,r);print(json.dumps(r),flush=True)
    if r["status"]!="paired_descriptive":raise SystemExit(2)
if __name__=="__main__":main()
