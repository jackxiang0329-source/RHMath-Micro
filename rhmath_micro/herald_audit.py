"""公开数学证明语料的流式质量审计；只读取文本，不执行代码，不自动准入训练。"""
import argparse,hashlib,json,re,unicodedata
from collections import Counter,defaultdict
from pathlib import Path

REPO="FrenzyMath/Herald_proofs"
REV="2d31b459df74d730bff85682de237d894b4eecfa"
FILE="data/train-00000-of-00001.parquet"
FIELDS=["id","name","formal_theorem","informal_theorem","formal_proof","informal_proof","header"]
PLACEHOLDER=re.compile(r"\b(sorry|admit|sorryAx|axiom|native_decide|run_tac|unsafe|elab|macro)\b")
INCOMPLETE=re.compile(r"\b(sorry|admitted|proof omitted|unable to analyze|proof is omitted)\b",re.I)
TOPICS={
 "measure":("Mathlib.MeasureTheory",),
 "analysis":("Mathlib.Analysis",),
 "algebra":("Mathlib.Algebra","Mathlib.GroupTheory","Mathlib.RingTheory","Mathlib.FieldTheory"),
 "topology":("Mathlib.Topology",),
 "linear_algebra":("Mathlib.LinearAlgebra",),
 "probability":("Mathlib.Probability",),
 "number_theory":("Mathlib.NumberTheory",),
}
def normalized(v):return " ".join(unicodedata.normalize("NFC",v).split())
def digest(v):return hashlib.sha256(normalized(v).encode()).hexdigest()
def topic(header):
    # 只按首个相关 import 分类；属于代理标签，不代表经人工认定的课程学科。
    for module in re.findall(r"\bMathlib(?:\.[A-Za-z0-9_]+)+",header):
        for k,prefixes in TOPICS.items():
            if any(module.startswith(p+".") or module==p for p in prefixes):return k
    return "other"
def inspect_row(r):
    if not isinstance(r,dict) or not all(isinstance(r.get(k),str) and r[k].strip() for k in FIELDS if k!="id") or type(r.get("id")) is not int:return None,"missing_fields"
    if any(len(r[k])>20000 for k in FIELDS if k!="id"):return None,"length_limit"
    statement=r["formal_theorem"].strip();proof=r["formal_proof"].strip()
    match=re.fullmatch(r"([\s\S]+?)\s*:=\s*by\s+sorry",statement)
    if not match:return None,"unsupported_statement_shape"
    prefix=match[1].strip()
    if not proof.startswith(prefix):return None,"statement_mismatch"
    tail=proof[len(prefix):].strip()
    if not re.match(r":=\s*by\b",tail):return None,"statement_mismatch"
    if PLACEHOLDER.search(prefix) or PLACEHOLDER.search(tail):return None,"placeholder_or_unapproved_construct"
    if INCOMPLETE.search(r["informal_proof"]) or len(r["informal_proof"])<120:return None,"incomplete_natural_proof"
    t=topic(r["header"])
    return dict(id=r["id"],name=r["name"],topic=t,statement_sha256=digest(prefix),natural_statement_sha256=digest(r["informal_theorem"]),formal_proof_sha256=digest(proof),natural_proof_sha256=digest(r["informal_proof"]),natural_proof_chars=len(r["informal_proof"]),review_status="candidate_only"),None

def audit(rows,limit=24):
    seen=set();natural=set();reasons=Counter();topics=Counter();groups=defaultdict(list);total=0
    for r in rows:
        total+=1
        rec,why=inspect_row(r)
        if why:reasons[why]+=1;continue
        a,b=rec["statement_sha256"],rec["natural_statement_sha256"]
        if a in seen or b in natural:reasons["duplicate_statement"]+=1;continue
        seen.add(a);natural.add(b);topics[rec["topic"]]+=1
        if rec["topic"]!="other" and len(groups[rec["topic"]])<limit:groups[rec["topic"]].append(rec)
    return dict(source=REPO,revision=REV,license="Apache-2.0",upstream_lean="4.11.0",total=total,candidates=sum(topics.values()),rejected=dict(reasons),topic_counts=dict(topics),review_candidates=dict(groups),admitted_for_training=0,scope="schema/lexical/statement-prefix checks only; no fresh Lean verification or natural-language proof correctness assessment; metadata only")

def main():
    p=argparse.ArgumentParser();p.add_argument("--input",required=True);p.add_argument("--out",required=True);a=p.parse_args()
    import pyarrow.parquet as pq
    path=Path(a.input)
    if path.stat().st_size>100_000_000:raise ValueError("file budget")
    f=pq.ParquetFile(path)
    if f.metadata.num_rows!=44553:raise ValueError("unexpected source row count")
    r=audit(x for batch in f.iter_batches(batch_size=128,columns=FIELDS) for x in batch.to_pylist())
    r["file_sha256"]=hashlib.sha256(path.read_bytes()).hexdigest()
    out=Path(a.out);out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({k:v for k,v in r.items() if k!="review_candidates"},ensure_ascii=False))
if __name__=="__main__":main()
