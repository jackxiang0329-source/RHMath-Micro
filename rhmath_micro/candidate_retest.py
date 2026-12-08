"""从固定归档重载真实增益候选，拒绝重训冒充复验。"""
import argparse,hashlib,json,time,random,math
from pathlib import Path
from dataclasses import asdict
from .proof_condition_data import dataset
from .candidate_retest_data import cases
from .reasoning_repair import BASES,Experiment,write,verified_rows,summarise,peak_memory,MAX_NEW,MAX_CONTEXT
from .training_gain import assess_gain

WEIGHT="9610835e97fc5f1b04adc48a72ef94c2a16adeedc76e968015b12262e80cec4c"
ARTIFACT=16183322437

def audit(folder):
    root=Path(folder).resolve()
    def read(p):
        if not p.is_file() or p.is_symlink() or p.stat().st_size>5_000_000:raise ValueError("unsafe metadata")
        return json.loads(p.read_text(encoding="utf-8"))
    m=read(root/"manifest.json");r=read(root/"metrics.json");train,dev,held=dataset()
    expected=dict(course="proof-condition",base=list(BASES["math"]),seed=42,threads=2,dtype="bfloat16",context=MAX_CONTEXT,max_new=MAX_NEW,beta=.1,anchor=.1,lr=1e-5,steps=len(train),free_keys=[c.key for c in held])
    if any(m.get(k)!=v for k,v in expected.items()):raise ValueError("configuration mismatch")
    for name,rows in (("train",train),("preference_dev",dev),("free_dev",[asdict(c) for c in held])):
        p=root/(name+".json")
        if read(p)!=rows or hashlib.sha256(p.read_bytes()).hexdigest()!=m["data_sha256"][name]:raise ValueError("data digest")
    if r.get("status")!="evaluated_development" or r.get("promotion")!="not_approved" or r.get("steps")!=16 or r.get("latest_stage")!="stage-0016" or r.get("weight_sha256")!=WEIGHT:
        raise ValueError("candidate identity")
    stage=root/r["latest_stage"];ad=stage/"adapter";w=ad/"adapter_model.safetensors"
    if stage.is_symlink() or ad.is_symlink() or not w.is_file() or w.is_symlink() or not 0<w.stat().st_size<=200_000_000 or hashlib.sha256(w.read_bytes()).hexdigest()!=WEIGHT:raise ValueError("weight digest")
    if any(p.is_symlink() or p.suffix in (".bin",".pt",".pth",".pkl") for p in ad.iterdir()):raise ValueError("unsafe adapter")
    cfg=read(ad/"adapter_config.json")
    if cfg.get("base_model_name_or_path")!=BASES["math"][0] or cfg.get("peft_type")!="LORA" or cfg.get("r")!=8 or set(cfg.get("target_modules",[]))!={"q_proj","v_proj"}:raise ValueError("adapter identity")
    steps=read(stage/"steps.json");sm=read(stage/"metrics.json");order=list(range(16));random.Random(42).shuffle(order)
    if [x["key"] for x in steps]!=[train[i]["key"] for i in order] or not all(math.isfinite(x["loss"]) for x in steps):raise ValueError("training order")
    for k in ("chosen_tokens","rejected_tokens"):
        if sum(x[k] for x in steps)!=r[k] or r[k]!=sm[k]:raise ValueError("token counts")
    if sm["weight_sha256"]!=WEIGHT or sm["steps"]!=16:raise ValueError("stage mismatch")
    before=verified_rows(root,"before",held,[c.key for c in held]);after=verified_rows(root,"after",held,[c.key for c in held])
    gate=assess_gain(before,after,[c.key for c in held])
    if gate!=r["gate"] or gate["decision"]!="development_candidate" or summarise(before)!=r["before"] or summarise(after)!=r["after"]:raise ValueError("original evaluation audit")
    return ad,r

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--archive",type=Path,required=True);p.add_argument("--out",type=Path,required=True);p.add_argument("--allow-download",action="store_true");p.add_argument("--audit-only",action="store_true")
    a=p.parse_args();ad,r=audit(a.archive);held=cases()
    a.out.mkdir(parents=True,exist_ok=False)
    report=dict(status="archive_verified",artifact=ARTIFACT,weight_sha256=WEIGHT,promotion="not_approved",source_gate=r["gate"],scope="independent newly authored public development only; complete numeric answer not proof verification")
    write(a.out/"data.json",[asdict(c) for c in held]);write(a.out/"metrics.json",report);print(json.dumps(report),flush=True)
    if a.audit_only:return
    import torch
    from peft import PeftModel
    torch.manual_seed(42);torch.set_num_threads(2)
    exp=Experiment(a.out,25,a.allow_download);base,tok,_=exp.load("math")
    model=PeftModel.from_pretrained(base,ad,is_trainable=False,local_files_only=True)
    before=[];after=[]
    for i,c in enumerate(held):
        pair={}
        for arm in (("before","after") if i%2==0 else ("after","before")):
            if arm=="before":
                with model.disable_adapter():pair[arm]=exp.evaluate(model,tok,[c],f"case-{i:02d}-{arm}")[0]
            else:pair[arm]=exp.evaluate(model,tok,[c],f"case-{i:02d}-{arm}")[0]
        before.append(pair["before"]);after.append(pair["after"])
        write(a.out/"before.json",before);write(a.out/"after.json",after)
    keys=[c.key for c in held];gate=assess_gain(before,after,keys)
    lost=[x["key"] for x,y in zip(before,after) if x["answer_correct"] and not y["answer_correct"]]
    new_conflicts=[x["key"] for x,y in zip(before,after) if not x["conflicting"] and y["conflicting"]]
    if lost or new_conflicts:
        gate["decision"]="reject_regression"
        if lost:gate["reasons"].append("answer_only_correctness_lost")
        if new_conflicts:gate["reasons"].append("new_answer_conflict")
    report.update(status="evaluated_development",gate=gate,answer_only_lost=lost,new_conflicts=new_conflicts,
        before=summarise(before),after=summarise(after),same_family=dict(before=summarise(before[:4]),after=summarise(after[:4])),
        transfer=dict(before=summarise(before[4:]),after=summarise(after[4:])),peak_rss_kib_linux=peak_memory())
    write(a.out/"metrics.json",report);print(json.dumps(report),flush=True)
if __name__=="__main__":main()
