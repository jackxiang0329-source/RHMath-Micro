"""磁盘型数学数据中心：固定版本、逐分片事务续扫、不可变训练窗口。"""
import argparse,hashlib,itertools,json,re,shutil,sqlite3,tempfile,time
from pathlib import Path
from collections import Counter
from contextlib import closing
from .openmath_distill import blocked_keys,qkey
from .math_backbone_probe import terminal,RATIONAL,TEXFRAC
from .public_corpus import SOURCES,admit
from .resource_preflight import GIB,snapshot,assess,portable_budget

# 新来源首次联网固定完整提交SHA，后续不跟随main漂移。
CATALOG={
 "openmath":(*SOURCES["openmath"],r"data/train-\d+-of-\d+\.parquet"),
 "openr1":(*SOURCES["openr1"],r"(?:data|extended)/train-\d+-of-\d+\.parquet"),
 "numina":("project-numina/NuminaMath-CoT",None,"apache-2.0",r"data/train-\d+-of-\d+\.parquet"),
 "metamath":("meta-math/MetaMathQA",None,"mit",r"MetaMathQA-395K\.json"),
 "mathinstruct":("TIGER-Lab/MathInstruct",None,"mit",r"MathInstruct\.json"),
}
# 数据卡要求逐子集许可；保守仅放行明确的MATH训练CoT。
MATHINSTRUCT_ALLOWED={"data/CoT/MATH_train.json"}
EXCLUSION_REV="1c727eb25bc700cd1395db88ef0684fb801b54aa"
SUBJECTS=("Abstract_algebra","Calculus_-_multivariable","Complex_analysis","Differential_equations","Linear_algebra","Probability")
BATCH=128

def db_path(root):return Path(root)/"data-center"/"catalog.sqlite3"

def connect(root):
    p=db_path(root);p.parent.mkdir(parents=True,exist_ok=True)
    db=sqlite3.connect(p,timeout=20)
    db.execute("PRAGMA journal_mode=DELETE")
    db.execute("PRAGMA synchronous=FULL")
    db.execute("PRAGMA cache_size=-16384")
    db.executescript("""
    CREATE TABLE IF NOT EXISTS sources(kind TEXT PRIMARY KEY, metadata TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS shards(kind TEXT NOT NULL,path TEXT NOT NULL,size INTEGER NOT NULL,cursor INTEGER NOT NULL DEFAULT 0,done INTEGER NOT NULL DEFAULT 0,PRIMARY KEY(kind,path));
    CREATE TABLE IF NOT EXISTS records(id INTEGER PRIMARY KEY,key TEXT UNIQUE NOT NULL,origin TEXT NOT NULL,tier TEXT NOT NULL,payload TEXT NOT NULL);
    CREATE INDEX IF NOT EXISTS record_origin ON records(origin,id);
    CREATE TABLE IF NOT EXISTS rejected(kind TEXT NOT NULL,reason TEXT NOT NULL,n INTEGER NOT NULL,PRIMARY KEY(kind,reason));
    CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT NOT NULL);
    """)
    return db

def stats(root):
    if not db_path(root).is_file():return {}
    with closing(sqlite3.connect(db_path(root),timeout=2)) as db:
        counts=dict(db.execute("SELECT origin,count(*) FROM records GROUP BY origin"))
        shards={k:dict(total=n,complete=d,scanned=c,raw_bytes=b) for k,n,d,c,b in db.execute("SELECT kind,count(*),sum(done),sum(cursor),sum(size) FROM shards GROUP BY kind")}
        return dict(accepted=counts,shards=shards,quality={k:n for k,n in db.execute("SELECT tier,count(*) FROM records GROUP BY tier")},rejected={k+":"+r:n for k,r,n in db.execute("SELECT kind,reason,n FROM rejected")})

def exclusion(root,db,allow_download=True):
    dest=Path(root)/"data-center"/"exclude";dest.mkdir(exist_ok=True)
    for name in SUBJECTS:
        p=dest/(name+".json")
        if not p.is_file():
            if not allow_download:raise ValueError("请先下载公开评测排除数据")
            from huggingface_hub import hf_hub_download
            src=hf_hub_download("UGMathBench/ugmathbench",repo_type="dataset",revision=EXCLUSION_REV,filename="data/"+name+".json")
            if Path(src).stat().st_size>3_000_000:raise ValueError("exclusion size")
            tmp=p.with_suffix(".partial");shutil.copyfile(src,tmp);tmp.replace(p)
    excluded=blocked_keys(dest)
    # 额外排除仓库已公开的开发集；不依赖网络推断近似重复。
    from .reasoning_repair_data import splits
    excluded.update(qkey(c.question) for rows in splits().values() for c in rows)
    from .quant_math_data import extended
    excluded.update(qkey(c.question) for c in extended())
    signature=hashlib.sha256("\n".join(sorted(excluded)).encode()).hexdigest()
    with db:
        old=db.execute("SELECT value FROM settings WHERE key='excluded'").fetchone()
        if old and old[0]!=signature:raise ValueError("评测排除版本变更，请建立新数据中心")
        db.execute("INSERT OR IGNORE INTO settings VALUES('excluded',?)",(signature,))
    return excluded,signature

def register(db,kind,api):
    name,rev,license,pattern=CATALOG[kind]
    old=db.execute("SELECT metadata FROM sources WHERE kind=?",(kind,)).fetchone()
    if old:
        m=json.loads(old[0])
        if m["dataset"]!=name or m["license"]!=license or not re.fullmatch("[0-9a-f]{40}",m["revision"]):raise ValueError("source identity")
        return m
    info=api.dataset_info(name,revision=rev or "main",files_metadata=True)
    if not info.sha or not re.fullmatch("[0-9a-f]{40}",info.sha) or (rev and info.sha!=rev) or not info.card_data or info.card_data.license!=license:raise ValueError("source revision/license: "+kind)
    files=sorted((s.rfilename,s.size) for s in info.siblings if re.fullmatch(pattern,s.rfilename))
    if not files or any(type(n) is not int or n<=0 for _,n in files):raise ValueError("missing shard metadata: "+kind)
    m=dict(dataset=name,revision=info.sha,license=license)
    with db:
        db.execute("INSERT INTO sources VALUES(?,?)",(kind,json.dumps(m,sort_keys=True)))
        db.executemany("INSERT INTO shards(kind,path,size) VALUES(?,?,?)",[(kind,f,n) for f,n in files])
    return m

def terminal_normalized(s):
    a=terminal(s)
    if a is not None:return s,a
    # 只接受明确的末尾答案声明，不从任意数字猜测。
    m=re.search(r"(?:^|\n|(?<=\. ))(?:The answer is|Therefore, the answer is|####)\s*:?\s*\$?("+RATIONAL+r")\$?[\s.!]*$",s,re.I)
    if not m:return s,None
    a=terminal("Answer: "+m.group(1))
    return (s+"\nAnswer: "+a,a) if a is not None else (s,None)

def normalize(row,kind,blocked):
    if not isinstance(row,dict):return None,"schema"
    if kind in ("openmath","openr1"):
        item,why=admit(row,kind)
        if why:return None,why
        item["tier"]="reference_agreement"
    else:
        if kind=="numina":
            q,s,src=(row.get(k) for k in ("problem","solution","source"))
        elif kind=="metamath":
            q,s,src=(row.get(k) for k in ("query","response","type"))
            original=row.get("original_question")
            if not isinstance(original,str) or qkey(original) in blocked or int(qkey(original)[:8],16)%5==0:return None,"original_heldout"
        elif kind=="mathinstruct":
            q,s,src=(row.get(k) for k in ("instruction","output","source"))
            if src not in MATHINSTRUCT_ALLOWED:return None,"subset_rights_or_format"
        else:raise ValueError("source")
        if not all(isinstance(x,str) for x in (q,s,src)) or not 20<=len(q)<=6000 or not 80<=len(s)<=150000:return None,"schema"
        if not src.strip() or re.search(r"test|eval|aime|amc|benchmark",src,re.I):return None,"source"
        if re.search(r"<\||</?(?:think|tool|assistant|analysis)|\x60{3}|\b(?:sorry|admit)\b",q+" "+s,re.I):return None,"control"
        s,a=terminal_normalized(s.strip())
        if a is None:return None,"no_exact_terminal"
        item=dict(key=qkey(q),question=q,solution=s,answer=a,origin=kind,problem_source=src,
            solution_sha256=hashlib.sha256(s.encode()).hexdigest(),tier="teacher_terminal_only")
    if item["key"] in blocked or int(item["key"][:8],16)%5==0:return None,"heldout"
    return item,None

def iter_rows(path,remote,kind):
    if remote.endswith(".json"):
        import ijson
        with Path(path).open("rb") as f:
            yield from ijson.items(f,"item")
    else:
        import pyarrow.parquet as pq
        columns={"openmath":("problem","expected_answer","generated_solution","problem_source"),
                 "openr1":("problem","answer","source","generations","is_reasoning_complete","correctness_math_verify","finish_reasons"),
                 "numina":("problem","solution","source")}[kind]
        pf=pq.ParquetFile(path,memory_map=False)
        try:
            if not set(columns)<=set(pf.schema_arrow.names):raise ValueError("parquet schema: "+kind)
            for batch in pf.iter_batches(batch_size=BATCH,columns=list(columns),use_threads=False):yield from batch.to_pylist()
        finally:pf.close()

def store_batch(db,kind,path,cursor,rows,blocked):
    rejected=Counter()
    with db:
        old=db.execute("SELECT cursor,done FROM shards WHERE kind=? AND path=?",(kind,path)).fetchone()
        if old!=(cursor,0):raise ValueError("cursor changed")
        for row in rows:
            item,why=normalize(row,kind,blocked)
            if why:rejected[why]+=1;continue
            cur=db.execute("INSERT OR IGNORE INTO records(key,origin,tier,payload) VALUES(?,?,?,?)",
                (item["key"],kind,item["tier"],json.dumps(item,ensure_ascii=False,separators=(",",":"))))
            if not cur.rowcount:rejected["duplicate"]+=1
        db.executemany("INSERT INTO rejected VALUES(?,?,?) ON CONFLICT(kind,reason) DO UPDATE SET n=n+excluded.n",
            [(kind,r,n) for r,n in rejected.items()])
        db.execute("UPDATE shards SET cursor=? WHERE kind=? AND path=?",(cursor+len(rows),kind,path))
    return cursor+len(rows)

def data_guard(root):
    if snapshot()[1]<3*GIB:raise RuntimeError("可用物理内存低于3GiB，已保留已提交批次")
    if shutil.disk_usage(root).free<20*GIB:raise RuntimeError("磁盘剩余不足20GiB，已保留已提交批次")

def process_shard(db,kind,path,rows,blocked,stop,root):
    cursor,done=db.execute("SELECT cursor,done FROM shards WHERE kind=? AND path=?",(kind,path)).fetchone()
    if done:return True
    iterator=iter(rows)
    try:
        sentinel=object()
        for i in range(cursor):
            if i%BATCH==0:
                if stop and stop.exists():return False
                data_guard(root)
            if next(iterator,sentinel) is sentinel:raise ValueError("shard shorter than cursor")
        while True:
            if stop and stop.exists():return False
            data_guard(root)
            batch=list(itertools.islice(iterator,BATCH))
            if not batch:break
            cursor=store_batch(db,kind,path,cursor,batch,blocked)
            if cursor%(BATCH*64)<BATCH:print(json.dumps(dict(source=kind,shard=path,scanned=cursor),ensure_ascii=False),flush=True)
        with db:db.execute("UPDATE shards SET done=1 WHERE kind=? AND path=?",(kind,path))
        return True
    finally:
        close=getattr(iterator,"close",None)
        if close:close()

def scan(root,stop):
    if not assess(*snapshot(),*portable_budget("scan"))["allowed"]:raise RuntimeError("数据处理需要5GiB可用物理内存（含3GiB余量）")
    from huggingface_hub import HfApi,hf_hub_download
    import pyarrow as pa
    pa.set_cpu_count(1);pa.set_io_thread_count(1)
    db=connect(root)
    try:
        blocked,_=exclusion(root,db);api=HfApi()
        sources={};errors={}
        for k in CATALOG:
            try:sources[k]=register(db,k,api)
            except Exception as exc:
                errors[k]=type(exc).__name__
                print(json.dumps(dict(status="source_registration_failed",source=k,error=str(exc)),ensure_ascii=False),flush=True)
        # 各来源轮流处理一个分片，避免先把千万条单一来源灌满磁盘。
        while True:
            pending=False
            for kind,m in sources.items():
                r=db.execute("SELECT path,size FROM shards WHERE kind=? AND done=0 ORDER BY path LIMIT 1",(kind,)).fetchone()
                if not r:continue
                pending=True
                if stop and stop.exists():return
                path,size=r
                data_guard(root)
                if shutil.disk_usage(root).free<size+20*GIB:raise RuntimeError("磁盘不足以容纳下一分片，已保留断点")
                print(json.dumps(dict(status="download",source=kind,shard=path,bytes=size),ensure_ascii=False),flush=True)
                local=hf_hub_download(m["dataset"],repo_type="dataset",revision=m["revision"],filename=path)
                if Path(local).stat().st_size!=size:raise ValueError("shard size mismatch")
                if not process_shard(db,kind,path,iter_rows(local,path,kind),blocked,stop,root):return
                print(json.dumps(dict(status="shard_done",source=kind,**stats(root)),ensure_ascii=False),flush=True)
            if not pending:break
        if errors:raise RuntimeError("部分来源登记失败："+", ".join(errors))
    finally:db.close()

def import_private(root,manifest):
    """仅导入用户逐题批准的固定Git JSON题解，不自动拉取账号内所有仓库。"""
    from .local_sft import build
    root=Path(root);db=connect(root)
    try:
        blocked,_=exclusion(root,db,False)
        private=root/"data-center"/"private";private.mkdir(exist_ok=True)
        if Path(manifest).stat().st_size>5_000_000:raise ValueError("manifest size")
        entries=json.loads(Path(manifest).read_text(encoding="utf-8"))
        stamp=hashlib.sha256(Path(manifest).read_bytes()).hexdigest()
        out=private/(stamp+".jsonl")
        if not out.exists():build(entries,out,output_root=private)
        with db:
            db.execute("INSERT OR IGNORE INTO sources VALUES(?,?)",("private",json.dumps(dict(dataset="local-reviewed-git",revision="local",license="human-reviewed"))))
            accepted=0
            with out.open(encoding="utf-8") as f:
                for line in f:
                    r=json.loads(line);q=r["question"];s,a=terminal_normalized(r["solution"]);key=qkey(q)
                    pair_hash=hashlib.sha256(json.dumps([q,r["solution"]],ensure_ascii=False,separators=(",",":")).encode()).hexdigest()
                    if r["review_status"]!="human_attested_not_machine_proved" or pair_hash!=r["pair_sha256"]:raise ValueError("private review hash")
                    if a is None or key in blocked or int(key[:8],16)%5==0 or re.search(r"<\||</?(?:think|tool|assistant|analysis)|\x60{3}",q+" "+s,re.I):continue
                    item=dict(key=key,question=q,solution=s,answer=a,origin="private",problem_source="reviewed-local",
                        solution_sha256=hashlib.sha256(s.encode()).hexdigest(),tier="human_attested",reviewed_pair_sha256=pair_hash)
                    accepted+=db.execute("INSERT OR IGNORE INTO records(key,origin,tier,payload) VALUES(?,?,?,?)",(key,"private",item["tier"],json.dumps(item,ensure_ascii=False))).rowcount
        print(json.dumps(dict(status="private_import",accepted=accepted),ensure_ascii=False),flush=True)
    finally:db.close()

def freeze(root,include_teacher=False,include_private=False):
    """建立初始不可变训练窗口；不更换现有训练计划、不覆盖已学权重。"""
    root=Path(root);dest=root/"public-corpus"
    if dest.exists():raise ValueError("已有冻结训练窗口；不会覆盖现有断点")
    db=connect(root)
    work=Path(tempfile.mkdtemp(prefix="freeze-",dir=root/"tmp"))
    try:
        ex=db.execute("SELECT value FROM settings WHERE key='excluded'").fetchone()
        if not ex:raise ValueError("未准备排除数据")
        filters=["reference_agreement"]
        if include_teacher:filters.append("teacher_terminal_only")
        if include_private:filters.append("human_attested")
        where="tier IN ("+",".join("?" for _ in filters)+")"
        origins=[r[0] for r in db.execute("SELECT DISTINCT origin FROM records WHERE "+where+" ORDER BY origin",filters)]
        # 每来源顺序读取，轮流出样；只冻结至20000条，完整数据库不删除。
        cursors=[iter(db.execute("SELECT payload FROM records WHERE origin=? AND "+where+" ORDER BY id LIMIT 20000",[k,*filters])) for k in origins]
        h=hashlib.sha256();counts=Counter();n=0
        with (work/"train.jsonl").open("xb") as f:
            while cursors and n<20000:
                remaining=[]
                for cur in cursors:
                    row=next(cur,None)
                    if row is None:continue
                    item=json.loads(row[0]);item["position"]=n
                    raw=(json.dumps(item,ensure_ascii=False,separators=(",",":"))+"\n").encode();f.write(raw);h.update(raw);counts[item["origin"]]+=1;n+=1
                    remaining.append(cur)
                    if n>=20000:break
                cursors=remaining
        if n<512:raise ValueError("冻结窗口至少需要512条合格数据")
        sources={k:json.loads(v) for k,v in db.execute("SELECT kind,metadata FROM sources") if k in counts}
        report=dict(schema=1,records=n,sha256=h.hexdigest(),counts=dict(counts),sources=sources,excluded_sha256=ex[0],
            plan_steps=1024 if n>=5000 else 256,scope="immutable initial window; teacher-terminal labels not independently verified; private only on explicit opt-in")
        (work/"manifest.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
        work.rename(dest);print(json.dumps(dict(status="window_frozen",**report),ensure_ascii=False),flush=True)
    finally:db.close()

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("action",choices=("scan","freeze","private"));p.add_argument("--root",type=Path,required=True);p.add_argument("--stop",type=Path);p.add_argument("--manifest",type=Path);p.add_argument("--include-teacher",action="store_true");p.add_argument("--include-private",action="store_true")
    a=p.parse_args()
    from .portable_trainer import storage
    root=storage(a.root)
    if a.action=="scan":scan(root,a.stop)
    elif a.action=="private":
        if a.manifest is None:p.error("reviewed manifest required")
        import_private(root,a.manifest)
    else:freeze(root,a.include_teacher,a.include_private)
if __name__=="__main__":main()
