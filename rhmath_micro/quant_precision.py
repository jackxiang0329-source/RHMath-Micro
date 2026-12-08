"""同一CPU引擎四种精度的数学评测，逐题退化否决；不自动晋级。"""
import argparse,json,time,hashlib,platform
from pathlib import Path
from dataclasses import asdict
from .gguf_bench import BASE,BASE_REVISION,ENGINE_REVISION,Server,validate_model,sha,prompt,summary,evaluate_pair
from .reasoning_repair import write
from .quant_math_data import extended

ARMS=("f16","q4","q5","q8")
def compare(results,keys):
    if set(results)!=set(ARMS):raise ValueError("missing arm")
    comparisons={arm:evaluate_pair(results["f16"],results[arm],keys) for arm in ARMS[1:]}
    for arm,r in comparisons.items():
        # evaluate_pair的旧q4键只是通用候选摘要，改成准确名称。
        r["candidate"]=r.pop("q4")
        r["precision"]=arm
    eligible=[arm for arm,r in comparisons.items() if r["gate"]["decision"] in ("development_candidate","speed_candidate")]
    # 无基线正确题时不能仅凭速度候选自动替换；所有选择均待独立复核。
    selected=min(eligible,key=lambda arm:(-comparisons[arm]["candidate"]["correct"],
        -comparisons[arm]["candidate"]["answer_correct"],comparisons[arm]["candidate"]["seconds"])) if eligible else None
    return dict(comparisons=comparisons,development_candidate=selected,promotion="not_approved",
        scope="18 public scalar development questions; correct EOS is not proof certification; single sequential CPU run, not Windows or repeated benchmark")

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--server",type=Path,required=True)
    p.add_argument("--models",type=Path,required=True);p.add_argument("--out",type=Path,required=True)
    p.add_argument("--threads",type=int,choices=(2,4),default=2)
    a=p.parse_args();m=json.loads((a.models/"manifest.json").read_text(encoding="utf-8"))
    if (m.get("base"),m.get("revision"),m.get("engine_revision"))!=(BASE,BASE_REVISION,ENGINE_REVISION):raise ValueError("source identity")
    exe=a.server.resolve()
    if not exe.is_file() or sha(exe)!=m["server_sha256"]:raise ValueError("server identity")
    models={k:validate_model(a.models/("model-"+k+".gguf"),m[k+"_sha256"]) for k in ARMS}
    if len({m[k+"_sha256"] for k in ARMS})!=len(ARMS):raise ValueError("identical model digests")
    if any(models[k].stat().st_size!=m[k+"_bytes"] for k in ARMS):raise ValueError("file size mismatch")
    a.out.mkdir(parents=True,exist_ok=False);cases=extended();keys=[c.key for c in cases]
    data_hash=write(a.out/"data.json",[asdict(c) for c in cases])
    write(a.out/"manifest.json",dict(source=m,data_sha256=data_hash,keys=keys,threads=a.threads,context=1024,max_new=192,
        machine=platform.platform(),processor=platform.processor(),arm_order=list(ARMS),
        prompt_sha256=[hashlib.sha256(prompt(c.question).encode()).hexdigest() for c in cases]))
    report=dict(status="partial",promotion="not_approved",arms={});write(a.out/"metrics.json",report)
    results={};deadline=time.monotonic()+30*60
    for arm in ARMS:
        folder=a.out/arm;folder.mkdir();rows=[]
        with Server(exe,models[arm],folder,a.threads,deadline) as server:
            for case in cases:
                row=server.generate(case);rows.append(row);write(folder/"rows.json",rows)
                print(json.dumps(dict(arm=arm,**{k:v for k,v in row.items() if k!="response"})),flush=True)
            report["arms"][arm]=dict(**summary(rows),peak_rss_bytes=server.peak,load_seconds=server.load_seconds,model_bytes=models[arm].stat().st_size)
        results[arm]=rows;write(a.out/"metrics.json",report)
    report.update(status="evaluated_development",**compare(results,keys))
    write(a.out/"metrics.json",report);print(json.dumps(report),flush=True)

if __name__=="__main__":main()
