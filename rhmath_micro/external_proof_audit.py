"""公开外部证明评测版本审计；只读取元数据，不执行外部 Lean 代码或用于训练。"""
import argparse,hashlib,json
from collections import Counter
from pathlib import Path

SOURCE="https://github.com/OpenBMB/MA-ProofBench"
REVISION="31bab4c78fd1b0c464e767d62e9202163d1e9029"
PATH="benchmark/ma_proofbench.jsonl"
BLOB="0d8d3caf85923a72722c379e7f6635084f0814cc"
BYTES=173727
FIELDS={"id","split","informal_statement","formal_statement","header","topic","tag","version"}

def git_blob(raw):
    return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()

def inspect(raw,check_pin=True):
    if not isinstance(raw,bytes) or not 0<len(raw)<=2_000_000:raise ValueError("invalid source size")
    if check_pin and (len(raw)!=BYTES or git_blob(raw)!=BLOB):raise ValueError("source does not match frozen Git blob")
    rows=[json.loads(line) for line in raw.decode("utf-8").splitlines() if line.strip()]
    seen=set();statements=set();splits=Counter();topics=Counter();versions=Counter()
    for r in rows:
        if not isinstance(r,dict) or set(r)!=FIELDS:raise ValueError("unexpected record fields")
        if type(r["id"]) is not int or any(not isinstance(r[k],str) or not r[k].strip() for k in FIELDS-{"id"}):raise ValueError("invalid fields")
        if r["split"] not in ("level1","level2"):raise ValueError("unexpected split")
        key=(r["split"],r["id"])
        if key in seen:raise ValueError("duplicate ID")
        seen.add(key);digest=hashlib.sha256(r["formal_statement"].strip().encode()).hexdigest()
        statements.add(digest);splits[r["split"]]+=1;topics[(r["split"],r["topic"])]+=1;versions[r["version"]]+=1
    if check_pin and splits!={"level1":100,"level2":100}:raise ValueError("unexpected frozen split sizes")
    return dict(source=SOURCE,revision=REVISION,git_blob=git_blob(raw),sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw),
        total=len(rows),unique_formal_strings=len(statements),splits=dict(splits),topics={f"{k[0]}:{k[1]}":v for k,v in sorted(topics.items())},versions=dict(versions),
        license="MIT upstream repository; source problem rights reviewed separately",scope="evaluation metadata audit only; no proof execution, training, retrieval indexing or accuracy result")

def main():
    p=argparse.ArgumentParser();p.add_argument("--input",required=True);p.add_argument("--out",required=True);a=p.parse_args()
    path=Path(a.input)
    if path.stat().st_size>2_000_000:raise ValueError("input too large")
    r=inspect(path.read_bytes());out=Path(a.out);out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(r,ensure_ascii=False))
if __name__=="__main__":main()
