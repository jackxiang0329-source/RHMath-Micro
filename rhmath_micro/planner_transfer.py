"""固定已训练LoRA的新增公开迁移集，禁止在此训练。"""
import argparse,json,hashlib
from pathlib import Path
from .academic_planner import CASES,NEGATIVE
from .planner_curriculum import generate,key
from .planner_adapt import evaluate
from .compare import BASES
from .solve import solve_request

WEIGHT_SHA="a91e23b0e0594576ce48ee03b8d7dbf454481e948b1cdd2a12cc0d1e1d1737a9"
TRAIN_SHA="0f284667b98f60d8c346dabd9b36a97223886751d5fa0130ee22edb75465b0f1"
TRANSFER=[
 ("TI1","求 x^3-4*x 从 -2 到 1 的有符号定积分（不是几何面积）。","polynomial_integral",dict(expr="x^3-4*x",a=-2,b=1),"9/4"),
 ("TI2","对 3*x^4-2*x+5 在区间 0 到 2 上积分，给出确切积分值。","polynomial_integral",dict(expr="3*x^4-2*x+5",a=0,b=2),"126/5"),
 ("TR1","求复变函数 (z^2+1)/(z-1)^3 在 z=1 的 Laurent 展开中 (z-1)^(-1) 的系数，即留数。","rational_residue",dict(numerator="x^2+1",denominator="(x-1)^3",point=1),"1"),
 ("TR2","有理函数 (2*z+1)/(z+3) 在孤立奇点 -3 处的留数为多少？","rational_residue",dict(numerator="2*x+1",denominator="x+3",point=-3),"-5"),
 ("TL1","未知数依次是 x,y,z，解三元实线性方程组 x+2*y-z=0；2*y+z=9；z=5。","linear_system",dict(matrix=[[1,2,-1],[0,2,1],[0,0,1]],rhs=[0,9,5]),"Matrix([[1], [2], [5]])"),
 ("TL2","求同时满足 4*x-3*y=-17 与 2*x+y=-1 的实数对，按 x,y 排序。","linear_system",dict(matrix=[[4,-3],[2,1]],rhs=[-17,-1]),"Matrix([[-2], [3]])"),
 ("TS1","数据横坐标0,1,2,3，纵坐标依次1,2,3,6。拟合 y=a+b*x，输出 a,b、x=4 预测值及残差平方和。","least_squares_prediction",dict(matrix=[[1,0],[1,1],[1,2],[1,3]],rhs=[1,2,3,6],predict=[[1,4]]),"(Matrix([[3/5], [8/5]]), Matrix([[7]]), 6/5)"),
 ("TS2","三个观测 (-1,3),(0,1),(1,3)，用带截距直线做普通最小二乘，输出截距与斜率、x=2 的预测、残差平方和。","least_squares_prediction",dict(matrix=[[1,-1],[1,0],[1,1]],rhs=[3,1,3],predict=[[1,2]]),"(Matrix([[7/3], [0]]), Matrix([[7/3]]), 8/3)"),
 ("TB1","X 取 -1,0,2，先验概率依次1/4,1/2,1/4；证据 E 的似然依次1/2,1/4,1。求给定 E 的分布、均值和方差。","bayes_posterior_moments",dict(values=[-1,0,2],priors=["1/4","1/2","1/4"],likelihoods=["1/2","1/4",1]),"(Matrix([[1/4], [1/4], [1/2]]), 3/4, 27/16)"),
 ("TB2","随机变量 X 的两值为 -2 与5，先验分别2/5、3/5；事件 B 在相应状态下概率3/4、1/2。求 B 条件下后验分布、期望和方差。","bayes_posterior_moments",dict(values=[-2,5],priors=["2/5","3/5"],likelihoods=["3/4","1/2"]),"(Matrix([[1/2], [1/2]]), 3/2, 49/4)"),
 ("TM1","马尔可夫链状态0,1,2。0到1和2各半；1留在1的概率1/3、到2的概率2/3；2吸收。初始在0和1各半。求各状态首次到2的期望以及初始分布下的期望。","markov_initial_hitting",dict(matrix=[[0,"1/2","1/2"],[0,"1/3","2/3"],[0,0,1]],target=2,initial=["1/2","1/2",0]),"(Matrix([[7/4], [3/2], [0]]), 13/8)"),
 ("TM2","三状态链0,1,2，0吸收，1必到0，2必到1。初始三状态等概率。计算各状态首次到0的期望步数及初始分布的加权期望。","markov_initial_hitting",dict(matrix=[[1,0,0],[1,0,0],[0,1,0]],target=0,initial=["1/3","1/3","1/3"]),"(Matrix([[0], [1], [2]]), 1)"),
]
TRANSFER_NEG=[
 ("TN1","证明每个紧自伴算子的非零谱由特征值构成。"),
 ("TN2","对函数 x^2 求某个区间的曲线下面积，区间未指定。"),
 ("TN3","求复函数 1/(z-a) 的留数，极点和参数没有给定数值。"),
 ("TN4","拟合 y=a+b*x，三个点横坐标都为1，要求唯一的截距和斜率。"),
 ("TN5","某马尔可夫链有两个吸收态，不知道初始分布和转移概率，求首次到指定状态的期望。"),
 ("TN6","X 取1,2，先验各半；给定概率为零的事件 E，求 E 条件下后验分布和方差。"),
]

def validate():
    old=generate();oldq={r["question"] for r in old}|{q for _,q,*_ in CASES}|{q for _,q in NEGATIVE}
    oldp={r["plan_sha256"] for r in old}|{key(dict(operation=o,parameters=p)) for _,_,o,p,_ in CASES}
    for i,q,o,p,ans in TRANSFER:
        if q in oldq or key(dict(operation=o,parameters=p)) in oldp:raise RuntimeError("exact overlap")
        r=solve_request(dict(operation=o,parameters=p))
        if r.get("answer")!=ans:raise RuntimeError((i,ans,r))
    if any(q in oldq for _,q in TRANSFER_NEG):raise RuntimeError("negative exact overlap")

def main():
    p=argparse.ArgumentParser();p.add_argument("--artifact",required=True);p.add_argument("--out",required=True);a=p.parse_args()
    validate()
    folder=Path(a.artifact)
    if hashlib.sha256((folder/"adapter/adapter_model.safetensors").read_bytes()).hexdigest()!=WEIGHT_SHA:raise ValueError("adapter hash mismatch")
    if hashlib.sha256((folder/"train.jsonl").read_bytes()).hexdigest()!=TRAIN_SHA:raise ValueError("training corpus hash mismatch")
    import torch
    from transformers import AutoModelForCausalLM,AutoTokenizer
    from peft import PeftModel
    torch.set_num_threads(2);torch.manual_seed(42)
    name,rev,arch=BASES["qwen"];kw=dict(revision=rev,trust_remote_code=False)
    tok=AutoTokenizer.from_pretrained(name,**kw)
    base=AutoModelForCausalLM.from_pretrained(name,torch_dtype=torch.float32,low_cpu_mem_usage=True,**kw)
    if base.config.model_type!=arch:raise ValueError("architecture")
    for k in ("temperature","top_p","top_k"):setattr(base.generation_config,k,None)
    before=evaluate(base,tok,192,TRANSFER,TRANSFER_NEG)
    model=PeftModel.from_pretrained(base,folder/"adapter",is_trainable=False)
    after=evaluate(model,tok,192,TRANSFER,TRANSFER_NEG)
    report=dict(base=name,revision=rev,adapter_sha256=WEIGHT_SHA,train_sha256=TRAIN_SHA,before=before,after=after,
        scope="new public transfer development set written after training; exact question and plan exclusion, related domains not secret benchmark; no training; candidate only")
    out=Path(a.out);out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({**{k:v for k,v in report.items() if k not in ("before","after")},"before":{k:v for k,v in before.items() if k!="rows"},"after":{k:v for k,v in after.items() if k!="rows"}},ensure_ascii=False))
if __name__=="__main__":main()
