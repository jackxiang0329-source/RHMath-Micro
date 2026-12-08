"""在原始搜索产物上执行确定性回退，不重新调用模型、不读取参考证书。"""
import argparse,json,time
from pathlib import Path
from .certificates import balanced as algebra_data
from .graph_certificates import balanced as graph_data
from .hybrid import solve

def evaluate(rows,search=None):
    by_key={}
    if search is not None:
        for r in search["rows"]:
            if r["key"] in by_key: raise ValueError("duplicate search row")
            by_key[r["key"]]=r
        if set(by_key)!={r["key"] for r in rows}: raise ValueError("search keys do not match development set")
    result=[];start=time.monotonic()
    for row in rows:
        candidates=[dict(text=a["text"],truncated=a.get("truncated",False)) for a in by_key.get(row["key"],{}).get("attempts",[])]
        r=solve(row["topic"],row["problem"],candidates)
        result.append(dict(topic=row["topic"],key=row["key"],**r))
    return dict(total=len(rows),model_verified=sum(r["source"]=="model" for r in result),
        tool_verified=sum(r["source"]=="tool" for r in result),unverified=sum(r["source"] is None for r in result),
        seconds=time.monotonic()-start,rows=result,scope="structured development problems only; tool results not neural accuracy")

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--search")
    p.add_argument("--out",required=True)
    a=p.parse_args()
    if a.search:
        search=json.loads(Path(a.search).read_text())
        report=evaluate(algebra_data("dev",1,20261210),search)
        report["search_base"]=search["base"]
        report["search_generated_tokens"]=search["total_generated_tokens"]
        report["search_seconds"]=search["seconds"]
    else:
        report=evaluate(algebra_data("dev",50,20261210)+graph_data("dev",50,20261211))
    path=Path(a.out);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k!="rows"},ensure_ascii=False))
if __name__=="__main__": main()
