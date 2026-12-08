"""外部证明失败诊断及目标分解基线，固定策略，不接受自由代码。"""
import argparse,json,re,subprocess,tempfile,time,hashlib
from pathlib import Path
from .external_proof_search import IDS,source,accepted
from .external_proof_audit import inspect

# 每个分支必须闭合全部目标；避免 first 在仅部分推进时提前成功。
STRATEGIES={
 "baseline":"first | solve_by_elim | aesop | exact? | positivity | norm_num | linarith | ring",
 "decompose":"first | (constructor <;> exact? <;> done) | (intro x <;> exact? <;> done) | (intros <;> solve_by_elim <;> done) | (fun_prop <;> done) | (exact? <;> done) | (aesop <;> done)",
}
def replace_proof(row,mode):
    name,code=source(row)
    if mode not in STRATEGIES:raise ValueError("unknown strategy")
    old="  "+STRATEGIES["baseline"]+"\n"
    if code.count(old)!=1:raise RuntimeError("baseline source changed")
    return name,code.replace(old,"  "+STRATEGIES[mode]+"\n")

def classify(log,rc):
    if rc==0:return "kernel_or_axiom_check"
    if re.search(r"unexpected token|unexpected end of input|invalid field|unknown identifier|unknown constant|unknown tactic|unexpected syntax|unknown module",log,re.I):return "parse_or_elaboration"
    if re.search(r"heartbeats|maximum recursion depth|deterministic timeout",log,re.I):return "resource_bound"
    if re.search(r"unsolved goals|failed|no goals to be solved|tactic",log,re.I):return "proof_search_failure"
    return "other_failure"

def execute(code,name,path,cwd,timeout=30):
    path.write_text(code,encoding="utf-8");start=time.monotonic()
    try:
        p=subprocess.run(["lake","env","lean",str(path)],cwd=cwd,capture_output=True,text=True,timeout=timeout,check=False)
        log=(p.stdout+p.stderr)[-12000:]
        ok=accepted(name,log,p.returncode)
        return dict(status="verified" if ok else "unverified",reason="verified" if ok else classify(log,p.returncode),returncode=p.returncode,seconds=time.monotonic()-start,log=log,source_sha256=hashlib.sha256(code.encode()).hexdigest())
    except subprocess.TimeoutExpired:
        return dict(status="timeout",reason="wall_clock_timeout",seconds=time.monotonic()-start,log="timeout")

def run(raw,cwd):
    inspect(raw)
    rows={r["id"]:r for r in (json.loads(x) for x in raw.decode().splitlines() if x.strip())}
    result=[]
    with tempfile.TemporaryDirectory(prefix="rhmath-proof-diagnostic-") as d:
        path=Path(d)/"Goal.lean"
        # 确认依赖、策略名称及公理审计真实可用。不是评测题，不计分。
        sanity="import Mathlib\nset_option maxHeartbeats 300000\ntheorem rh_diagnostic (x : ℝ) : x=x := by\n  "+STRATEGIES["decompose"]+"\n#print axioms rh_diagnostic\n"
        check=execute(sanity,"rh_diagnostic",path,cwd)
        if check["status"]!="verified":raise RuntimeError("positive control failed: "+check["log"])
        for i in IDS:
            r=rows[i]
            name,code=replace_proof(r,"decompose")
            record=execute(code,name,path,cwd)
            record.update(id=i,split=r["split"],topic=r["topic"])
            result.append(record)
            # 不只输出退出码；直接显示诊断，避免只依赖短期产物。
            print(json.dumps(record,ensure_ascii=False),flush=True)
    groups={}
    for split in ("level1","level2"):
        a=[r for r in result if r["split"]==split]
        groups[split]=dict(total=len(a),verified=sum(r["status"]=="verified" for r in a),seconds=sum(r["seconds"] for r in a))
    counts={}
    for r in result:counts[r["reason"]]=counts.get(r["reason"],0)+1
    return dict(total=len(result),verified=sum(r["status"]=="verified" for r in result),groups=groups,diagnostics=counts,positive_control=check,rows=result,
      scope="fixed decomposition strategy on previously inspected public development subset; not independent test or language model performance")

def main():
    p=argparse.ArgumentParser();p.add_argument("--input",required=True);p.add_argument("--mathlib",required=True);p.add_argument("--out",required=True);a=p.parse_args()
    report=run(Path(a.input).read_bytes(),a.mathlib)
    out=Path(a.out);out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k!="rows"},ensure_ascii=False))
if __name__=="__main__":main()
