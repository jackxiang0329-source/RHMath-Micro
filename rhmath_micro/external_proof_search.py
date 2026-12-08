"""固定公开题面与固定策略的外部证明搜索；不接受用户或模型 Lean 代码。"""
import argparse,json,re,subprocess,tempfile,time,hashlib
from pathlib import Path
from .external_proof_audit import inspect

IDS=(1,4,9,15,16,23,102,104,109,110,112,131)
PATTERN=re.compile(r"import Mathlib\s+theorem (ma_proofbench_l[12]_\d+)\b([\s\S]*?)\s*:=\s*by\s+sorry")
FORBIDDEN=re.compile(r"\b(sorry|admit|axiom|unsafe|run_tac|elab|macro|set_option|by|theorem|def|import|example|namespace|section|end|attribute|syntax|notation|instance|opaque|abbrev)\b|[#\x60]|/-|--")
TACTIC="first | solve_by_elim | aesop | exact? | positivity | norm_num | linarith | ring"
AXIOMS={"propext","Classical.choice","Quot.sound"}

def source(row):
    m=PATTERN.fullmatch(row["formal_statement"].strip())
    if not m or FORBIDDEN.search(m[2]) or len(m[2])>4000 or row["header"].strip()!="import Mathlib":
        raise ValueError("unsupported statement structure")
    name=m[1]
    if not name.startswith("ma_proofbench_l"+row["split"][-1]+"_"):
        raise ValueError("split mismatch")
    code="import Mathlib\nset_option maxHeartbeats 300000\nset_option maxRecDepth 512\ntheorem "+name+m[2]+" := by\n  "+TACTIC+"\n#print axioms "+name+"\n"
    return name,code

def accepted(name,log,rc):
    if rc!=0 or "sorryAx" in log or "declaration uses 'sorry'" in log:return False
    if f"'{name}' does not depend on any axioms" in log:return True
    m=re.search(r"'"+re.escape(name)+r"' depends on axioms: \[([^\]]*)\]",log)
    return bool(m and set(x.strip() for x in m[1].split(",") if x.strip())<=AXIOMS)

def run(raw,lean=("lake","env","lean"),cwd=None,timeout=30):
    audit=inspect(raw)
    rows={r["id"]:r for r in (json.loads(x) for x in raw.decode().splitlines() if x.strip())}
    selected=[rows[i] for i in IDS]
    if len({(r["split"],r["topic"]) for r in selected})!=12:raise ValueError("stratification mismatch")
    results=[]
    with tempfile.TemporaryDirectory(prefix="rhmath-external-proof-") as d:
        p=Path(d)/"Goal.lean"
        for row in selected:
            t=time.monotonic()
            rec={k:row[k] for k in ("id","split","topic")}
            try:
                name,code=source(row)
                p.write_text(code,encoding="utf-8")
                proc=subprocess.run([*lean,str(p)],cwd=cwd,capture_output=True,text=True,timeout=timeout,check=False)
                log=(proc.stdout+proc.stderr)[-10000:]
                rec.update(status="verified" if accepted(name,log,proc.returncode) else "unverified",returncode=proc.returncode,log=log,proof_source_sha256=hashlib.sha256(code.encode()).hexdigest())
            except subprocess.TimeoutExpired:rec.update(status="timeout")
            except ValueError as e:rec.update(status="unsupported",reason=str(e))
            rec["seconds"]=time.monotonic()-t;results.append(rec)
            print(json.dumps({k:v for k,v in rec.items() if k!="log"},ensure_ascii=False),flush=True)
    groups={}
    for split in ("level1","level2"):
        sub=[r for r in results if r["split"]==split]
        groups[split]={"total":len(sub),"verified":sum(r["status"]=="verified" for r in sub),"timeout":sum(r["status"]=="timeout" for r in sub),"unsupported":sum(r["status"]=="unsupported" for r in sub)}
    return dict(data_sha256=audit["sha256"],groups=groups,total=len(results),verified=sum(r["status"]=="verified" for r in results),seconds=sum(r["seconds"] for r in results),rows=results,scope="fixed tactic symbolic baseline, 12 public stratified eligible statements; no neural model, no secret test")

def main():
    p=argparse.ArgumentParser();p.add_argument("--input",required=True);p.add_argument("--mathlib",required=True);p.add_argument("--out",required=True);a=p.parse_args()
    r=run(Path(a.input).read_bytes(),cwd=a.mathlib)
    out=Path(a.out);out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({k:v for k,v in r.items() if k!="rows"},ensure_ascii=False))
if __name__=="__main__":main()
