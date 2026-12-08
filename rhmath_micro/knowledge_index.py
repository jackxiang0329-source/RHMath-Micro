"""仅本地、只读 Git 快照知识索引。不得将私有语料上传公开仓库或作为盲测。"""
import argparse,hashlib,json,re,sqlite3,subprocess
from pathlib import Path
from pathlib import PurePosixPath

ALLOWED={".md",".tex",".txt"}
DENY=re.compile(r"(^|[/_.-])(test|tests|eval|evaluation|benchmark|benchmarks|validation|dev|heldout|blind|secret|license|readme|agents)([/_.-]|$)",re.I)
# 本地检索仅采用字符二元组与 ASCII 词，避免依赖额外大模型。
def terms(text):
    chunks=re.findall(r"[\u3400-\u9fff]+|[A-Za-z0-9_]+",text.lower())
    out=[]
    for c in chunks:
        if re.fullmatch(r"[\u3400-\u9fff]+",c):
            out.extend(c if len(c)==1 else [c[i:i+2] for i in range(len(c)-1)])
        else:out.append(c[:80])
    return out

def git(root,*args):
    return subprocess.run(["git","-C",str(root),*args],check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30).stdout

def chunks(text,size=1200):
    # 固定上限分段并保留重叠；不声称按数学证明语义切分。
    for i in range(0,len(text),size-150):
        part=text[i:i+size].strip()
        if part:yield i,part
        if i+size>=len(text):break

def local_dir():
    return (Path.home()/".rhmath-micro").resolve()

def validate_source(entry):
    if not isinstance(entry,dict) or set(entry)!={"root","revision","id","rights_reviewed","include_prefixes"}:
        raise ValueError("invalid local source manifest")
    if entry["rights_reviewed"] is not True:raise ValueError("rights review required")
    if not isinstance(entry["id"],str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,40}",entry["id"]):raise ValueError("source id")
    rev=entry["revision"]
    if not isinstance(rev,str) or not re.fullmatch(r"[a-f0-9]{40}",rev):raise ValueError("pin full Git SHA")
    root=Path(entry["root"]).expanduser().resolve()
    if Path(git(root,"rev-parse","--show-toplevel").decode().strip()).resolve()!=root:raise ValueError("root is not checkout")
    if git(root,"rev-parse",rev+"^{commit}").decode().strip()!=rev:raise ValueError("not pinned commit")
    prefixes=entry["include_prefixes"]
    if not isinstance(prefixes,list) or not prefixes or len(prefixes)>100:raise ValueError("explicit include prefixes required")
    for p in prefixes:
        if not isinstance(p,str) or not p or p.startswith("/") or "\\" in p or any(x in ("",".","..") for x in p.split("/")):raise ValueError("unsafe prefix")
    return root,rev,prefixes

def allowed(path,prefixes):
    return PurePosixPath(path).suffix.lower() in ALLOWED and not DENY.search(path) and any(path==p or path.startswith(p+"/") for p in prefixes)

def build(entries,db,max_files=2000,max_bytes=30_000_000):
    if not isinstance(entries,list) or not 1<=len(entries)<=100:raise ValueError("source count")
    if type(max_files)is not int or not 1<=max_files<=20000 or type(max_bytes)is not int or not 1<=max_bytes<=200_000_000:raise ValueError("budget")
    db=Path(db).expanduser().resolve()
    # 用户资料只写在专用用户目录，不能写入任何 Git 工作区。
    if not db.is_relative_to(local_dir()) or db==local_dir():raise ValueError("index must stay under ~/.rhmath-micro")
    for ancestor in (db.parent,*db.parent.parents):
        if (ancestor/".git").exists():raise ValueError("index cannot reside inside a Git checkout")
    sources=[(e,*validate_source(e)) for e in entries]
    if len({e["id"] for e in entries})!=len(entries):raise ValueError("duplicate source ID")
    db.parent.mkdir(parents=True,exist_ok=True)
    if db.exists():raise ValueError("choose new database path; do not overwrite")
    count=used=parts=skipped=0
    seen=set()
    con=sqlite3.connect(db)
    try:
        con.execute("CREATE VIRTUAL TABLE kb USING fts5(tokens, body UNINDEXED, source UNINDEXED, revision UNINDEXED, path UNINDEXED, offset UNINDEXED, sha256 UNINDEXED, tokenize='unicode61')")
        for e,root,rev,prefixes in sources:
            for item in git(root,"ls-tree","-r","-z",rev).split(b"\0"):
                if not item:continue
                meta,path=item.split(b"\t",1);mode,kind,sha=meta.decode().split()
                path=path.decode("utf-8",errors="replace")
                if mode not in ("100644","100755") or kind!="blob" or not allowed(path,prefixes):continue
                if count>=max_files or used>=max_bytes:break
                size=int(git(root,"cat-file","-s",sha))
                if not 0<size<=500_000 or used+size>max_bytes:skipped+=1;continue
                raw=git(root,"cat-file","blob",sha)
                digest=hashlib.sha256(raw).hexdigest()
                if digest in seen:skipped+=1;continue
                try:body=raw.decode("utf-8")
                except UnicodeDecodeError:skipped+=1;continue
                seen.add(digest);count+=1;used+=len(raw)
                for offset,part in chunks(body):
                    con.execute("INSERT INTO kb VALUES(?,?,?,?,?,?,?)",(" ".join(terms(part)),part,e["id"],rev,path,offset,digest));parts+=1
        con.commit()
    except BaseException:
        con.close();db.unlink(missing_ok=True);raise
    finally:con.close()
    return dict(files=count,chunks=parts,bytes=used,skipped=skipped,scope="local retrieval only; rights review and semantic decontamination remain separate")

def search(db,question,k=5):
    if not isinstance(question,str) or not 1<=len(question)<=2000 or type(k)is not int or not 1<=k<=20:raise ValueError("query bounds")
    db=Path(db).expanduser().resolve()
    if not db.is_relative_to(local_dir()) or not db.is_file():raise ValueError("invalid local index")
    keys=list(dict.fromkeys(terms(question)))[:40]
    if not keys:return []
    match=" OR ".join('"'+t.replace('"','""')+'"' for t in keys)
    con=sqlite3.connect(db.as_uri()+"?mode=ro",uri=True)
    try:
        rows=con.execute("SELECT body,source,revision,path,offset,sha256,bm25(kb) FROM kb WHERE kb MATCH ? ORDER BY bm25(kb),rowid LIMIT ?",(match,k)).fetchall()
    finally:con.close()
    return [dict(zip(("excerpt","source","revision","path","offset","sha256","rank"),r)) for r in rows]

def main():
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest="cmd",required=True)
    b=sub.add_parser("build");b.add_argument("--manifest",required=True);b.add_argument("--db",required=True)
    q=sub.add_parser("search");q.add_argument("--db",required=True);q.add_argument("--question",required=True);q.add_argument("--k",type=int,default=5)
    a=p.parse_args()
    if a.cmd=="build":
        report=build(json.loads(Path(a.manifest).expanduser().read_text(encoding="utf-8")),a.db)
    else:report=search(a.db,a.question,a.k)
    print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=="__main__":main()
