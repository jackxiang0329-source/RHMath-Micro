"""公开课程开发样例，显式参考答案；不用于训练，不等于竞赛盲测。"""
import argparse,json,time,statistics
from pathlib import Path
from .academic_text import answer

# 参考值用手工解析公式给定，未从工具结果反向生成。
CASES=[
 ("calculus","求 (x-x^2)^2 在 [0,1] 上的定积分","1/30"),
 ("calculus","求 x^4-2*x+1 在 [-1,2] 上的定积分","33/5"),
 ("calculus","求 x^5-3*x^3+2 的 3 阶导数","60*x**2 - 18"),
 ("calculus","求 (x+1)^4 的 2 阶导数","12*x**2 + 24*x + 12"),
 ("algebra","求方程 x^2-5*x+6=0 的全部实根","(2, 3)"),
 ("algebra","求方程 x^2+4=0 的全部实根","()"),
 ("algebra","求多项式 x^4-1 除以 x^2+1 的商和余数","(x**2 - 1, 0)"),
 ("algebra","求多项式 x^3+1 除以 x-2 的商和余数","(x**2 + 2*x + 4, 9)"),
 ("analysis","求首项为 2, 公比为 1/3 的无穷等比级数的和","3"),
 ("analysis","求首项为 3, 公比为 -1/2 的无穷等比级数的和","2"),
 ("linear","求矩阵 [[2,1],[1,2]] 的特征多项式","lambda**2 - 4*lambda + 3"),
 ("linear","求矩阵 [[1,1,0],[0,2,1],[0,0,3]] 的特征多项式","lambda**3 - 6*lambda**2 + 11*lambda - 6"),
 ("linear","求矩阵 [[1,1],[0,1]] 的 8 次幂","Matrix([[1, 8], [0, 1]])"),
 ("linear","求矩阵 [[0,-1],[1,0]] 的 4 次幂","Matrix([[1, 0], [0, 1]])"),
 ("linear","解线性方程组 A=[[2,1],[1,-1]], b=[5,1], Ax=b","Matrix([[2], [1]])"),
 ("linear","解线性方程组 A=[[1,2,0],[0,1,1],[0,0,3]], b=[5,5,9], Ax=b","Matrix([[1], [2], [3]])"),
 ("statistics","求最小二乘解 A=[[1,0],[1,1],[1,2]], b=[1,2,4]","Matrix([[5/6], [3/2]])"),
 ("statistics","求最小二乘解 A=[[1,0],[1,0],[0,1]], b=[1,3,5]","Matrix([[2], [5]])"),
 ("stochastic","求转移矩阵 [[\"3/4\",\"1/4\"],[\"1/2\",\"1/2\"]] 的平稳分布","Matrix([[2/3], [1/3]])"),
 ("stochastic","求转移矩阵 [[\"1/2\",\"1/4\",\"1/4\"],[\"1/4\",\"1/2\",\"1/4\"],[\"1/4\",\"1/4\",\"1/2\"]] 的平稳分布","Matrix([[1/3], [1/3], [1/3]])"),
 ("optimization","求二次函数 f(x)=1/2*x^T*A*x+b^T*x+c 的最小值和最小点, A=[[2,0],[0,4]], b=[-2,-8], c=0","(Matrix([[1], [2]]), -9)"),
 ("optimization","求二次函数 f(x)=1/2*x^T*A*x+b^T*x+c 的最小值和最小点, A=[[2,1],[1,2]], b=[-3,-3], c=5","(Matrix([[1], [1]]), 2)"),
 ("ode","解初值问题 y'+(2)*y=2*x+1, y(0)=3","x + 3*exp(-2*x)"),
 ("ode","解初值问题 y'+(0)*y=3*x^2, y(0)=2","x**3 + 2"),
]
NEGATIVE=[
 "证明广义黎曼猜想",
 "求矩阵 [[1,2],[2,4]] 的逆矩阵",
 "求首项为 1, 公比为 2 的无穷等比级数的和",
 "求 x/(x-1) 在 [0,2] 上的定积分",
 "求转移矩阵 [[1,0],[0,1]] 的平稳分布",
 "求方程 x^3-x=0 的全部实根",
 "求 x^2 的 2 阶导数，另求 x 的导数",
]
def run():
    rows=[]
    for topic,q,expected in CASES:
        start=time.perf_counter();r=answer(q);elapsed=time.perf_counter()-start
        rows.append(dict(topic=topic,question=q,expected=expected,result=r,seconds=elapsed,
            correct=r.get("status")=="verified" and r.get("answer")==expected))
    negative=[dict(question=q,rejected=answer(q)["status"]=="unverified") for q in NEGATIVE]
    times=sorted(r["seconds"] for r in rows)
    return dict(total=len(rows),correct=sum(r["correct"] for r in rows),
        negative_total=len(negative),negative_rejected=sum(r["rejected"] for r in negative),
        median_ms=1000*statistics.median(times),p95_ms=1000*times[(95*len(times)+99)//100-1],
        rows=rows,negative=negative,scope="public supported-template symbolic tool development cases; warm process, excludes startup and neural reasoning")
def main():
    p=argparse.ArgumentParser();p.add_argument("--out",default="artifacts/academic.json");a=p.parse_args()
    r=run();out=Path(a.out);out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({k:v for k,v in r.items() if k not in ("rows","negative")},ensure_ascii=False))
    if r["correct"]!=r["total"] or r["negative_rejected"]!=r["negative_total"]:
        for row in r["rows"]:
            if not row["correct"]: print(json.dumps(row,ensure_ascii=False))
        raise SystemExit(1)
if __name__=="__main__":main()
