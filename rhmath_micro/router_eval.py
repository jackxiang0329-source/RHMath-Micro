"""文本入口评估：不将金标结构化参数传入路由器。"""
import argparse,json,time
from pathlib import Path
from .certificates import balanced
from .graph_certificates import balanced as graphs
from .hybrid import verify
from .routing import answer

def run():
    rows=balanced("dev",50,20261213)+graphs("dev",50,20261213)
    records=[]
    start=time.monotonic()
    for row in rows:
        result=answer(row["question"])
        valid=result.get("topic")==row["topic"] and verify(row["topic"],row["problem"],result.get("certificate"))
        records.append(dict(topic=row["topic"],key=row["key"],status=result["status"],valid=valid))
    extras=[
        ("求 48 和 18 的最大公约数。","bezout",[48,18]),
        ("计算 １０１ 与 ３７ 的最大公约数。","bezout",[101,37]),
        ("求矩阵 A=[[3,2],[1,1]] 的逆矩阵。","matrix_inverse",[3,2,1,1]),
        ("升幂系数 P=[1,2,3,4,5,6],D=[1,0,1];求商和余数。","polynomial",[[1,2,3,4,5,6],[1,0,1]]),
    ]
    paraphrases=[]
    for q,topic,p in extras:
        result=answer(q)
        paraphrases.append(dict(question=q,valid=result.get("topic")==topic and verify(topic,p,result.get("certificate"))))
    unsupported=["证明任意偶数可分解为两个素数之和","求矩阵 A=[[1,2],[2,4]] 的逆矩阵。","计算 30 和 18 的最大公约数。再计算 1+2","求 gcd(30,18),并给出整数 s,t 使 18s+30t=gcd。"]
    negative=[dict(question=q,rejected=answer(q)["status"]=="unverified") for q in unsupported]
    return dict(total=len(records),verified=sum(r["valid"] for r in records),paraphrases_total=len(paraphrases),paraphrases_verified=sum(r["valid"] for r in paraphrases),
        unsupported_total=len(negative),unsupported_rejected=sum(r["rejected"] for r in negative),seconds=time.monotonic()-start,
        rows=records,paraphrases=paraphrases,negative=negative,scope="template-language tool routing; not general language understanding or neural accuracy")
def main():
    p=argparse.ArgumentParser();p.add_argument("--out",required=True);a=p.parse_args()
    report=run();out=Path(a.out);out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k not in ("rows","paraphrases","negative")},ensure_ascii=False))
if __name__=="__main__": main()
