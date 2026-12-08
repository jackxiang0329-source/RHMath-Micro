"""冻结 Herald 的受限形式证明复验与模型监督数据。拒绝自由 Lean 程序。"""
import argparse,hashlib,json,re,subprocess,tempfile,time
from collections import Counter
from pathlib import Path
from .herald_audit import FIELDS,TOPICS,inspect_row

DATA_SHA="4b60fe33b7818d21d4d8e880adf3f9704fd1b5f5553eb3a03fc36bc8db9d5c29"
AXIOMS={"propext","Classical.choice","Quot.sound"}
IMPORT=re.compile(r"import Mathlib(?:\.[A-Za-z0-9_]+)+")
DECL=re.compile(r"(?:theorem|lemma) ([A-Za-z_][A-Za-z0-9_'.]*)\s+(.+?)\s*:=\s*by\s+sorry")
FORBIDDEN=re.compile(r"\b(sorry|sorryAx|admit|axiom|unsafe|native_decide|run_tac|elab|macro|by|do|set_option|theorem|lemma|def|import|namespace|section|end|attribute|syntax|notation|instance|opaque|abbrev|where|include|omit|initialize)\b|[#\x60\";]|/-|--")
# 只接收少量简单单行策略，禁止任意代码、宏、字符串及嵌套 tactic。
TACTIC=re.compile(r"(?:rfl|assumption|exact [\w.₀-₉α-ωΑ-Ω' ()⟨⟩,]+|(?:rw|simp|simpa|simp only|simpa only) ?(?:\[[\w.₀-₉α-ωΑ-Ω' ,←]+\])?(?: using [\w.₀-₉α-ωΑ-Ω' ()]+)?)",re.UNICODE)

def proof_allowed(text):
    return isinstance(text,str) and 1<=len(text)<=320 and "\n" not in text and not FORBIDDEN.search(text) and bool(TACTIC.fullmatch(text.strip()))

def context(header):
    if not isinstance(header,str) or len(header)>5000:raise ValueError("header budget")
    lines=[x.strip() for x in header.splitlines() if x.strip()]
    if not 1<=len(lines)<=50:raise ValueError("header lines")
    imports=[];decls=[]
    for line in lines:
        if IMPORT.fullmatch(line) and not decls:
            imports.append(line);continue
        # 只允许声明式上下文；保留顺序，不删除上下文或篡改前提。
        if re.fullmatch(r"open(?: scoped)?(?: [A-Za-z_][A-Za-z0-9_'.]*)+",line) or re.fullmatch(r"universes?(?: [A-Za-z_][A-Za-z0-9_']*)+",line):
            decls.append(line);continue
        if line.startswith("variable ") or line.startswith("variables "):
            content=line.split(" ",1)[1]
            if len(content)<=500 and not FORBIDDEN.search(content) and ":=" not in content and re.fullmatch(r"[\w\s:.,'(){}\[\]⦃⦄*→↔×+−∗≤≥=<>ℕℤℝℂ∀∈∣|!⁻¹ᵒᵈ-]+",content) and content[0] in "({[⦃":
                decls.append(line);continue
        raise ValueError("unsupported header declaration")
    if not imports:raise ValueError("missing import")
    return imports,decls

def prepare_reason(r):
    meta,reason=inspect_row(r)
    if reason:return None,"initial_"+reason
    if meta["topic"] not in TOPICS:return None,"other_topic"
    try:imports,decls=context(r["header"])
    except ValueError:return None,"header"
    stmt=r["formal_theorem"].strip()
    if "\n" in stmt or len(stmt)>500:return None,"statement_shape"
    m=DECL.fullmatch(stmt)
    if not m:return None,"declaration"
    name,goal=m.groups()
    if not goal or FORBIDDEN.search(goal) or not goal.count(":"):return None,"goal"
    prefix=stmt.rsplit(":=",1)[0].strip()
    full=r["formal_proof"].strip()
    if not full.startswith(prefix):return None,"prefix"
    tail=re.fullmatch(r":=\s*by\s+(.+)",full[len(prefix):].strip())
    if not tail:return None,"proof_shape"
    proof=tail[1].strip()
    if not proof_allowed(proof):return None,"proof_grammar"
    if re.search(r"(?<![\w.])"+re.escape(name)+r"(?![\w.])",proof):return None,"original_name"
    module="\n".join(sorted(set(imports)))
    digest=hashlib.sha256(module.encode()).hexdigest()
    partition="dev" if int(digest[:8],16)%5==0 else "train"
    return dict(id=r["id"],topic=meta["topic"],partition=partition,header="\n".join(imports+decls),goal=goal,proof=proof,
        statement_sha256=meta["statement_sha256"],module_group=digest,source_name=name),None

def prepare(r):
    return prepare_reason(r)[0]

def lean_source(r,proof):
    if not proof_allowed(proof):raise ValueError("proof outside restricted grammar")
    context(r["header"])
    if FORBIDDEN.search(r["goal"]) or "\n" in r["goal"]:
        raise ValueError("unsafe prepared statement")
    if re.search(r"(?<![\w.])"+re.escape(r["source_name"])+r"(?![\w.])",proof):raise ValueError("direct original theorem reference")
    return r["header"]+"\nset_option maxHeartbeats 100000\nset_option maxRecDepth 256\nset_option autoImplicit false\ntheorem rh_herald_checked "+r["goal"]+" := by\n  "+proof+"\n#print axioms rh_herald_checked\n"

def verify(r,proof,cwd,path):
    start=time.monotonic()
    try:code=lean_source(r,proof)
    except ValueError:return dict(status="rejected",seconds=time.monotonic()-start)
    path.write_text(code,encoding="utf-8")
    try:
        p=subprocess.run(["lake","env","lean",str(path)],cwd=cwd,capture_output=True,text=True,timeout=25,check=False)
        log=(p.stdout+p.stderr)[-3000:]
        m=re.search(r"'rh_herald_checked' depends on axioms: \[([^\]]*)\]",log)
        ax_ok="'rh_herald_checked' does not depend on any axioms" in log or bool(m and set(a.strip() for a in m[1].split(",") if a.strip())<=AXIOMS)
        status="verified" if p.returncode==0 and ax_ok and "sorryAx" not in log and "declaration uses 'sorry'" not in log else "unverified"
        return dict(status=status,seconds=time.monotonic()-start,returncode=p.returncode,log=log,code_sha256=hashlib.sha256(code.encode()).hexdigest())
    except subprocess.TimeoutExpired:return dict(status="timeout",seconds=time.monotonic()-start)

def select(rows):
    limits={"train":8,"dev":3};counts=Counter();selected=[];seen=set();rejected=Counter()
    for raw in rows:
        r,reason=prepare_reason(raw)
        if not r:rejected[reason]+=1;continue
        k=(r["partition"],r["topic"]);d=r["statement_sha256"]
        if counts[k]>=limits[k[0]] or d in seen:rejected["cap_or_duplicate"]+=1;continue
        seen.add(d);counts[k]+=1;selected.append(r)
    return selected,dict(rejected)

def main():
    p=argparse.ArgumentParser();p.add_argument("--input",required=True);p.add_argument("--mathlib",required=True);p.add_argument("--out",required=True);a=p.parse_args()
    import pyarrow.parquet as pq
    path=Path(a.input)
    if path.stat().st_size>100_000_000 or hashlib.sha256(path.read_bytes()).hexdigest()!=DATA_SHA:raise ValueError("frozen data digest mismatch")
    f=pq.ParquetFile(path)
    rows,rejected=select(x for batch in f.iter_batches(batch_size=128,columns=FIELDS) for x in batch.to_pylist())
    print(json.dumps(dict(selected=len(rows),selection_rejections=rejected),ensure_ascii=False),flush=True)
    out=Path(a.out);out.mkdir(parents=True,exist_ok=True);accepted={"train":[],"dev":[]};attempts=[]
    with tempfile.TemporaryDirectory(prefix="herald-proof-") as d:
        file=Path(d)/"Goal.lean"
        for r in rows:
            check=verify(r,r["proof"],a.mathlib,file)
            rec=dict(id=r["id"],topic=r["topic"],partition=r["partition"],**check);attempts.append(rec)
            if check["status"]=="verified":accepted[r["partition"]].append(dict(r,kernel_check=check))
            print(json.dumps({k:v for k,v in rec.items() if k!="log"},ensure_ascii=False),flush=True)
    groups={k:dict(Counter(r["topic"] for r in v)) for k,v in accepted.items()}
    eligible=len(accepted["train"])>=16 and len(groups["train"])>=4 and len(accepted["dev"])>=4
    if {r["module_group"] for r in accepted["train"]}&{r["module_group"] for r in accepted["dev"]}:raise RuntimeError("group overlap")
    for k,v in accepted.items():
        (out/(k+".jsonl")).write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in v),encoding="utf-8")
    report=dict(total=len(rows),selection_rejections=rejected,verified={k:len(v) for k,v in accepted.items()},topics=groups,eligible=eligible,
      failures=dict(Counter(r["status"] for r in attempts)),attempts=attempts,scope="restricted formal proof only; no natural proof certification; Mathlib library may contain original theorem; related public development")
    (out/"admission.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k!="attempts"},ensure_ascii=False),flush=True)
if __name__=="__main__":main()
