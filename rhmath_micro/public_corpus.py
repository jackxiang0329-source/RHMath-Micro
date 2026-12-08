"""大规模公开数学训练语料：固定来源、流式准入、确定性数据游标。"""
import argparse,hashlib,itertools,json,re,shutil
from collections import Counter
from pathlib import Path
from .openmath_distill import SOURCE as OM,REVISION as OM_REV,blocked_keys,qkey,check
from .openr1_long_curriculum import SOURCE as R1,REVISION as R1_REV,trace_text
from .math_backbone_probe import terminal

SOURCES={"openmath":(OM,OM_REV,"cc-by-4.0"),"openr1":(R1,R1_REV,"apache-2.0")}
OPENMATH_SOURCES={"math","math_train","gsm8k","augmented_math","augmented_gsm8k"}
def admit(row,kind):
    if not isinstance(row,dict):return None,"schema"
    if kind=="openmath":
        source=row.get("problem_source")
        if not isinstance(source,str) or source.lower() not in OPENMATH_SOURCES:return None,"source"
        # 重用原有严格有理数终答筛选；增强题多数投票答案并非真值证明。
        r,why=check(dict(row,problem_source="math"))
        if why:return None,why
        q,s,a=r["question"],r["solution"],r["answer"]
    elif kind=="openr1":
        q,a,source=(row.get(k) for k in ("problem","answer","source"))
        if not all(isinstance(x,str) for x in (q,a,source)) or not source.strip() or not 20<=len(q)<=3000 or not 1<=len(a)<=200:return None,"schema"
        if re.search(r"test|eval|aime|amc",source,re.I):return None,"source"
        a=terminal("Answer: "+a.strip()) or terminal(a.strip())
        if a is None:return None,"reference"
        fields=[row.get(k) for k in ("generations","is_reasoning_complete","correctness_math_verify","finish_reasons")]
        if not all(isinstance(x,list) for x in fields) or not 1<=len(fields[0])<=8 or len({len(x) for x in fields})!=1:return None,"flags"
        valid=[]
        for raw,complete,correct,finish in zip(*fields):
            if complete is not True or correct is not True or finish not in ("stop","eos","eos_token"):continue
            text=trace_text(raw)
            if text and terminal(text)==a:valid.append(text)
        if not valid:return None,"trace"
        s=min(valid,key=len)
    else:raise ValueError("unknown dataset")
    if re.search(r"<\||</?(?:think|tool|assistant|analysis)",q+" "+s,re.I):return None,"control"
    key=qkey(q)
    if int(key[:8],16)%5==0:return None,"reserved_partition"
    return dict(key=key,question=q,solution=s,answer=a,origin=kind,problem_source=source,
                solution_sha256=hashlib.sha256(s.encode()).hexdigest()),None

def write_corpus(streams,blocked,out,cap):
    """逐条写入不可变JSONL；统计实际接受数，而不是上游宣称数据量。"""
    if not 1<=cap<=500000:raise ValueError("corpus cap")
    out=Path(out)
    out.mkdir(parents=True,exist_ok=False)
    counts=Counter();reasons=Counter();scans=Counter();seen=set(blocked);h=hashlib.sha256()
    total=0
    with (out/"train.jsonl.partial").open("xb") as f:
        for kind,rows,quota in streams:
            if kind not in SOURCES or not 0<=quota<=cap:raise ValueError("source quota")
            if quota==0:continue
            try:
                for row in rows:
                    scans[kind]+=1
                    item,why=admit(row,kind)
                    if why:reasons[kind+":"+why]+=1;continue
                    if item["key"] in seen:reasons[kind+":duplicate_or_blocked"]+=1;continue
                    if total%1024==0 and shutil.disk_usage(out).free<5*1024**3:raise RuntimeError("low disk")
                    seen.add(item["key"]);item["position"]=total
                    raw=(json.dumps(item,ensure_ascii=False,separators=(",",":"))+"\n").encode()
                    f.write(raw);h.update(raw);total+=1;counts[kind]+=1
                    if counts[kind]>=quota or total>=cap:break
            finally:
                close=getattr(rows,"close",None)
                if close:close()
            if total>=cap:break
    if not total:raise RuntimeError("no accepted records")
    (out/"train.jsonl.partial").rename(out/"train.jsonl")
    report=dict(schema=1,records=total,sha256=h.hexdigest(),counts=dict(counts),scanned=dict(scans),
                rejected=dict(reasons),excluded_keys=len(blocked),excluded_sha256=hashlib.sha256("\n".join(sorted(blocked)).encode()).hexdigest(),
                sources={k:dict(dataset=v[0],revision=v[1],license=v[2]) for k,v in SOURCES.items() if counts[k]},
                scope="exact dedup and rational terminal agreement only; near-duplicate, proof and underlying rights review remain")
    return report

def parquet_rows(path,scan):
    """本地Parquet分批只读，避免远程Arrow/异步流迭代的原生线程退出问题。"""
    import pyarrow.parquet as pq
    if type(scan) is not int or scan<0:raise ValueError("scan")
    columns=("problem","expected_answer","generated_solution","problem_source")
    pf=pq.ParquetFile(path,memory_map=False)
    try:
        if not set(columns)<=set(pf.schema_arrow.names):raise ValueError("parquet schema")
        remaining=scan
        for batch in pf.iter_batches(batch_size=128,columns=list(columns),use_threads=False):
            if remaining<=0:break
            rows=batch.slice(0,min(remaining,batch.num_rows)).to_pylist()
            remaining-=len(rows)
            yield from rows
    finally:
        pf.close()

def build(out,blocked,cap,openmath_scan,r1_scan,split="train_1M",r1_config="default",extra_hashes=None):
    import pyarrow as pa
    # 限制Arrow线程池；主动关闭被提前截断的流，避免退出时后台线程仍活动。
    pa.set_cpu_count(1)
    pa.set_io_thread_count(1)
    from huggingface_hub import HfApi,hf_hub_download
    if not 0<=openmath_scan<=5000000 or not 0<=r1_scan<=132000 or not (openmath_scan or r1_scan):raise ValueError("scan budget")
    if split not in ("train_1M","train_2M","train_5M") or r1_config not in ("default","extended"):raise ValueError("source config")
    excluded=blocked_keys(blocked)
    if extra_hashes:
        for line in Path(extra_hashes).read_text(encoding="utf-8").splitlines():
            if not re.fullmatch("[0-9a-f]{64}",line):raise ValueError("invalid extra holdout hash")
            excluded.add(line)
    def rows(kind,scan):
        name,rev,license=SOURCES[kind]
        info=HfApi().dataset_info(name,revision=rev)
        if info.sha!=rev or not info.card_data or info.card_data.license!=license:raise RuntimeError("source revision/license mismatch")
        if kind=="openmath":
            # 固定版本数据卡声明 data/train_1M-* 等Parquet路径。
            # 每次只下载需要扫描的分片，不下载全部百万样本。
            api=HfApi()
            files=sorted(p for p in api.list_repo_files(name,repo_type="dataset",revision=rev)
                if re.fullmatch(r"data/"+re.escape(split)+r"-\d+-of-\d+\.parquet",p))
            if not files:raise RuntimeError("fixed OpenMath parquet shards missing")
            remaining=scan
            for file in files:
                if remaining<=0:break
                if shutil.disk_usage(Path(out).parent).free<6*1024**3:raise RuntimeError("low shard disk")
                local=hf_hub_download(repo_id=name,repo_type="dataset",revision=rev,filename=file)
                for item in parquet_rows(local,remaining):
                    remaining-=1
                    yield item
            return
        from datasets import load_dataset
        kw=dict(revision=rev,split="train",streaming=True)
        ds=load_dataset(name,r1_config,**kw)
        it=iter(ds)
        try:yield from itertools.islice(it,scan)
        finally:
            if hasattr(it,"close"):it.close()
            del it,ds
            import gc
            gc.collect()
    # R1优先保留最多20%名额；若合格长链样本不足，OpenMath仍可补足总量。
    def streams():
        if r1_scan:yield "openr1",rows("openr1",r1_scan),max(1,cap//5) if openmath_scan else cap
        if openmath_scan:yield "openmath",rows("openmath",openmath_scan),cap
    report=write_corpus(streams(),excluded,out,cap)
    report.update(openmath_split=split,r1_config=r1_config,requested_cap=cap,openmath_reader="local_parquet_serial_batches")
    (Path(out)/"manifest.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    return report

def verified_window(folder,expected_sha,offset):
    folder=Path(folder)
    m=json.loads((folder/"manifest.json").read_text(encoding="utf-8"))
    path=folder/"train.jsonl"
    if m.get("schema")!=1 or not re.fullmatch("[0-9a-f]{64}",expected_sha or "") or m.get("sha256")!=expected_sha or not 0<=offset<m["records"]:raise ValueError("corpus manifest/cursor")
    h=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):h.update(chunk)
    if h.hexdigest()!=expected_sha:raise ValueError("corpus digest")
    def rows():
        with path.open(encoding="utf-8") as f:
            for i,line in enumerate(f):
                if i<offset:continue
                r=json.loads(line)
                if r["position"]!=i or qkey(r["question"])!=r["key"] or int(r["key"][:8],16)%5==0 or hashlib.sha256(r["solution"].encode()).hexdigest()!=r["solution_sha256"] or terminal(r["solution"])!=r["answer"]:raise ValueError("corpus record mismatch")
                if r["origin"] not in m["sources"]:raise ValueError("corpus source")
                from .data_center import CATALOG
                kind=r["origin"];meta=m["sources"][kind]
                if kind=="private":
                    if meta!={"dataset":"local-reviewed-git","revision":"local","license":"human-reviewed"} or r.get("tier")!="human_attested":raise ValueError("private corpus source")
                elif kind in CATALOG:
                    name,rev,license,_=CATALOG[kind]
                    if meta.get("dataset")!=name or meta.get("license")!=license or not re.fullmatch("[0-9a-f]{40}",meta.get("revision","")) or (rev and meta["revision"]!=rev):raise ValueError("corpus source identity")
                else:raise ValueError("unknown corpus source")
                yield dict(key=r["key"],question=r["question"],target=r["solution"]+"\nAnswer: "+r["answer"],answer=r["answer"],domain="teacher",position=i,origin=r["origin"])
    return rows(),m

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",required=True);p.add_argument("--blocked",required=True)
    p.add_argument("--cap",type=int,default=100000);p.add_argument("--openmath-scan",type=int,default=1000000);p.add_argument("--r1-scan",type=int,default=93733)
    p.add_argument("--split",choices=("train_1M","train_2M","train_5M"),default="train_1M")
    p.add_argument("--r1-config",choices=("default","extended"),default="default");p.add_argument("--extra-holdout-hashes")
    a=p.parse_args()
    print(json.dumps(build(a.out,a.blocked,a.cap,a.openmath_scan,a.r1_scan,a.split,a.r1_config,a.extra_holdout_hashes),ensure_ascii=False,indent=2),flush=True)
if __name__=="__main__":main()
