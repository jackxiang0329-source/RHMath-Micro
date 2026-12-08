"""不同于首批24题的公开开发样例：高阶文本入口与结构化综合题分开计量。"""
import argparse,json,time,statistics
from pathlib import Path
from .solve import solve_request

TEXT=[
 ("complex","求有理函数 1 除以 x-3 在 x=3 处的留数","1"),
 ("calculus","求有理函数 1 除以 (x+1)^2 在 [0,2] 上的定积分","2/3"),
 ("calculus","求 x^2-4*x+3 在 [0,3] 上的最大值和最小值","((2,), -1, (0,), 3)"),
 ("linear","求矩阵 [[1,0,2],[0,1,3]] 的秩与零空间基","(2, 1, Matrix([[-2], [-3], [1]]))"),
 ("linear","求矩阵 [[2,0],[0,3]] 的有理特征基及对角矩阵","(Matrix([[1, 0], [0, 1]]), Matrix([[2, 0], [0, 3]]))"),
 ("ode","解初值问题 y''+(0)*y'+(0)*y=0, y(0)=1, y'(0)=2","2*x + 1"),
 ("stochastic",'求转移矩阵 [["1/4","3/4"],[0,1]] 到状态 1 的首次到达期望时间(状态从0编号)',"Matrix([[4/3], [0]])"),
 ("algebra","求素数域 GF(7) 上升幂系数 f=[1,0,1], g=[1] 的扩展多项式最大公因式","(1, 0, 1)"),
 ("statistics",'已知先验概率 ["1/2","1/2"], 似然概率 ["1/4","3/4"], 求后验概率',"Matrix([[1/4], [3/4]])"),
 ("pde","求区间 [0,pi] 上的热方程齐次 Dirichlet 解, 扩散系数=3, 正弦初值系数=[3]","3*exp(-3*t)*sin(x)"),
 ("optimization","求等式约束二次规划 f=1/2*x^T*H*x+b^T*x+c, Cx=d 的最小点和最小值, H=[[2,0],[0,2]], b=[0,0], c=0, C=[[1,1]], d=[4]","(Matrix([[2], [2]]), 8, Matrix([[-4]]))"),
 ("recurrence","已知线性递推系数 [3], 从0开始的初值 [2], 求 a_5","486"),
 ("statistics",'离散随机变量取值 [-1,1], 对应概率 ["1/2","1/2"], 求期望和方差',"(0, 1)"),
]
COMPOSITE=[
 ("least_squares_prediction",dict(matrix=[[1],[1],[1]],rhs=[1,2,3],predict=[[2]]),"(Matrix([[2]]), Matrix([[4]]), 2)"),
 ("bayes_posterior_moments",dict(values=[0,4],priors=["1/2","1/2"],likelihoods=["1/4","3/4"]),"(Matrix([[1/4], [3/4]]), 3, 3)"),
 ("markov_initial_hitting",dict(matrix=[["1/4","3/4"],[0,1]],target=1,initial=["1/2","1/2"]),"(Matrix([[4/3], [0]]), 2/3)"),
 ("triangle_integral",dict(terms=[[2,0,1],[0,1,1]],a=1,b=2),"5/6"),
]
NEGATIVE=[
 "求有理函数 x-1 除以 x-1 在 [0,2] 上的定积分",
 "求有理函数 1 除以 x^2-2 在 [0,2] 上的定积分",
 "求有理函数 1 除以 x 在 [0,1] 上的定积分",
 "求 x^2-4*x+3 在 [3,0] 上的最大值和最小值",
 "已知线性递推系数 [1,1], 从0开始的初值 [1], 求 a_5",
 "求素数域 GF(6) 上升幂系数 f=[1,0,1], g=[1] 的扩展多项式最大公因式",
 "离散随机变量取值 [1,2], 对应概率 [1,1], 求期望和方差",
 "求矩阵 [[1,1],[0,1]] 的有理特征基及对角矩阵",
]
def run():
    rows=[]
    def one(group,topic,request,expected):
        start=time.perf_counter();r=solve_request(request);ms=(time.perf_counter()-start)*1000
        rows.append(dict(group=group,topic=topic,request=request,expected=expected,result=r,ms=ms,correct=r.get("status")=="verified" and r.get("answer")==expected))
    for topic,q,a in TEXT:one("text",topic,dict(question=q),a)
    for op,p,a in COMPOSITE:one("composite",op,dict(operation=op,parameters=p),a)
    neg=[dict(question=q,rejected=solve_request(dict(question=q))["status"]=="unverified") for q in NEGATIVE]
    groups={}
    for g in ("text","composite"):
        v=[r for r in rows if r["group"]==g];ms=sorted(r["ms"] for r in v)
        groups[g]=dict(total=len(v),correct=sum(r["correct"] for r in v),p50_ms=statistics.median(ms),p95_ms=ms[(95*len(ms)+99)//100-1])
    return dict(groups=groups,negative_total=len(neg),negative_rejected=sum(r["rejected"] for r in neg),rows=rows,negative=neg,scope="public supported development cases; warm process, not blind test or language model accuracy")
def main():
    p=argparse.ArgumentParser();p.add_argument("--out",default="artifacts/academic-mixed.json");a=p.parse_args()
    report=run();path=Path(a.out);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k not in ("rows","negative")},ensure_ascii=False))
    failed=[r for r in report["rows"] if not r["correct"]]
    if failed or report["negative_rejected"]!=report["negative_total"]:
        print(json.dumps(failed,ensure_ascii=False));raise SystemExit(1)
if __name__=="__main__":main()
