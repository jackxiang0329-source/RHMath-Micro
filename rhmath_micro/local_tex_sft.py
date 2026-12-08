"""自有LaTeX题解本地提取及审核清单；从不编译TeX或执行宏。"""
import argparse,hashlib,json,re
from pathlib import Path
from .local_sft import private_path,sha,norm
from .knowledge_index import git,DENY

ENV=re.compile(r"\\(begin|end)\{(exercise|solution)\}")
RISK=re.compile(r"\\(?:input|include|write|openout|read|catcode|csname|directlua|usepackage|documentclass|includegraphics|href|url)\b")
def extract(raw):
    if not isinstance(raw,str) or len(raw)>2_000_000:raise ValueError("source budget")
    # 注释不作为环境边界；原始文本不改写。含注释的配对交由人工另行整理。
    masked=re.sub(r"(?<!\\)%[^\n]*",lambda m:" "*len(m[0]),raw)
    stack=None;previous=None;pairs=[]
    for m in ENV.finditer(masked):
        event,name=m.groups()
        if event=="begin":
            if stack is not None:raise ValueError("nested exercise/solution")
            stack=(name,m.start(),m.end())
        else:
            if stack is None or stack[0]!=name:raise ValueError("unbalanced environment")
            _,start,body=stack;stack=None
            text=raw[body:m.start()].strip()
            if name=="exercise":previous=(text,m.end())
            elif previous is not None:
                q,finish=previous;gap=raw[finish:start];previous=None
                if gap.strip() or not 10<=len(q)<=6000 or not 30<=len(text)<=12000 or RISK.search(q+"\n"+text) or re.search(r"(?<!\\)%",q+"\n"+text):continue
                # 不解释可选参数、图形依赖及复杂宏语义，人工审核必要。
                if q.startswith("[") or text.startswith("["):continue
                pair=sha(json.dumps([q,text],ensure_ascii=False,separators=(",",":")).encode())
                pairs.append(dict(question=q,solution=text,pair_sha256=pair,question_sha256=sha(norm(q).encode())))
    if stack is not None:raise ValueError("unterminated environment")
    return pairs
def snapshot(root,revision,path):
    root=Path(root).expanduser().resolve()
    if Path(git(root,"rev-parse","--show-toplevel").decode().strip()).resolve()!=root:raise ValueError("source root")
    if not isinstance(revision,str) or not re.fullmatch(r"[0-9a-f]{40}",revision) or git(root,"rev-parse",revision+"^{commit}").decode().strip()!=revision:raise ValueError("pin commit")
    if not isinstance(path,str) or not path.endswith(".tex") or DENY.search(path) or "\\" in path or any(x in ("",".","..") for x in path.split("/")):raise ValueError("source path")
    items=[i for i in git(root,"ls-tree","-z",revision,"--",path).split(b"\0") if i]
    if len(items)!=1:raise ValueError("exact source")
    meta,name=items[0].split(b"\t",1);mode,kind,blob=meta.decode().split()
    if name.decode()!=path or mode not in ("100644","100755") or kind!="blob":raise ValueError("unsafe source")
    if not 0<int(git(root,"cat-file","-s",blob))<=2_000_000:raise ValueError("blob budget")
    raw=git(root,"cat-file","blob",blob)
    return extract(raw.decode("utf-8")),sha(raw)
def discover(root,revision,path):
    pairs,blob=snapshot(root,revision,path)
    return dict(revision=revision,path=path,blob_sha256=blob,candidates=[dict(index=i,pair_sha256=r["pair_sha256"],question_sha256=r["question_sha256"]) for i,r in enumerate(pairs)],scope="metadata only, no mathematical admission")
def build(manifest,output):
    if not isinstance(manifest,list) or not 1<=len(manifest)<=5000:raise ValueError("manifest size")
    from .academic_planner import CASES,NEGATIVE
    from .planner_transfer import TRANSFER,TRANSFER_NEG
    from .reasoning_curriculum import generate
    heldout=[r["question"] for r in generate("dev",2,20261208)]+[r[1] for r in (*CASES,*NEGATIVE,*TRANSFER,*TRANSFER_NEG)]
    seen={sha(norm(q).encode()) for q in heldout};cached={};out=private_path(output);rows=[]
    if out.exists():raise ValueError("new output required")
    for e in manifest:
        fields={"root","revision","path","index","reviewed_sha256","rights_reviewed","math_reviewed","partition"}
        if not isinstance(e,dict) or set(e)!=fields or e["rights_reviewed"] is not True or e["math_reviewed"] is not True or e["partition"]!="train":raise ValueError("explicit review required")
        k=(e["root"],e["revision"],e["path"])
        if k not in cached:
            if len(cached)>=100:raise ValueError("source count budget")
            cached[k]=snapshot(*k)
        pairs,blob=cached[k]
        i=e["index"]
        if type(i)is not int or not 0<=i<len(pairs):raise ValueError("pair index")
        r=pairs[i]
        if r["pair_sha256"]!=e["reviewed_sha256"]:raise ValueError("review digest mismatch")
        if r["question_sha256"] in seen:continue
        seen.add(r["question_sha256"])
        rows.append(dict(r,revision=e["revision"],path=e["path"],index=i,blob_sha256=blob,review_status="human_attested_not_machine_proved"))
    if not rows:raise ValueError("no accepted data")
    raw="".join(json.dumps(r,ensure_ascii=False)+"\n" for r in rows).encode()
    if len(raw)>50_000_000:raise ValueError("output budget")
    out.parent.mkdir(parents=True,exist_ok=True)
    with out.open("xb") as f:f.write(raw)
    return dict(records=len(rows),sha256=sha(raw),scope="private reviewed TeX source pairs; exact dedup; no proof certification")
def main():
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest="cmd",required=True)
    d=sub.add_parser("discover");d.add_argument("--root",required=True);d.add_argument("--revision",required=True);d.add_argument("--path",required=True)
    b=sub.add_parser("build");b.add_argument("--manifest",required=True);b.add_argument("--out",required=True)
    a=p.parse_args()
    result=discover(a.root,a.revision,a.path) if a.cmd=="discover" else build(json.loads(private_path(a.manifest).read_text(encoding="utf-8")),a.out)
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=="__main__":main()
