"""本地小模型语义规划实验；候选工具结果不能认证原题语义。"""
import argparse,json,time
from pathlib import Path
from .solve import solve_request
from .compare import BASES

# 先测六个不同课程子域；字段固定，未开放任意工具调用。
SCHEMAS={
 "polynomial_integral":"expr:含x的多项式字符串,a:下限,b:上限",
 "rational_residue":"numerator:分子多项式字符串,denominator:分母多项式字符串,point:有理极点",
 "linear_system":"matrix:系数矩阵,rhs:右端向量",
 "least_squares_prediction":"matrix:设计矩阵,rhs:观测向量,predict:预测设计矩阵",
 "bayes_posterior_moments":"values:取值列表,priors:先验概率列表,likelihoods:对应似然概率列表",
 "markov_initial_hitting":"matrix:行随机转移矩阵,target:从0开始的目标状态编号,initial:初始分布",
}
# 独立手算答案，题面不使用统一入口的固定格式。
CASES=[
 ("I1","对函数 x^2-2*x+2，从 x=0 到 x=2 求其曲线下面积。","polynomial_integral",dict(expr="x^2-2*x+2",a=0,b=2),"8/3"),
 ("I2","求三次函数 x^3+1 在 1 至 3 之间的积分。","polynomial_integral",dict(expr="x^3+1",a=1,b=3),"22"),
 ("R1","复函数 f(z)=(z+1)/(z-2)^2 在 z=2 的留数是多少？","rational_residue",dict(numerator="x+1",denominator="(x-2)^2",point=2),"1"),
 ("R2","求复函数 1/(z*(z-1)^2) 在 z=1 的留数。","rational_residue",dict(numerator="1",denominator="x*(x-1)^2",point=1),"-1"),
 ("L1","联立求解 2*x+y=5 以及 x-y=1，按 x,y 顺序给出解。","linear_system",dict(matrix=[[2,1],[1,-1]],rhs=[5,1]),"Matrix([[2], [1]])"),
 ("L2","解方程组 x+2*y=8，3*x-y=3，未知量按 x,y 排列。","linear_system",dict(matrix=[[1,2],[3,-1]],rhs=[8,3]),"Matrix([[2], [3]])"),
 ("S1","用 y=a+b*x 最小二乘拟合点 (0,1),(1,2),(2,4)，求 a,b、x=3 的预测值及残差平方和。","least_squares_prediction",dict(matrix=[[1,0],[1,1],[1,2]],rhs=[1,2,4],predict=[[1,3]]),"(Matrix([[5/6], [3/2]]), Matrix([[16/3]]), 1/6)"),
 ("S2","常数回归拟合三个观测 1,2,3，模型 y=a，预测任意新点，输出 a、预测值与残差平方和。","least_squares_prediction",dict(matrix=[[1],[1],[1]],rhs=[1,2,3],predict=[[1]]),"(Matrix([[2]]), Matrix([[2]]), 2)"),
 ("B1","随机变量 X 只取 0 和 4，先验各为 1/2；观察事件 E 的条件概率依次为 1/4 和 3/4。求给定 E 后的分布、均值和方差。","bayes_posterior_moments",dict(values=[0,4],priors=["1/2","1/2"],likelihoods=["1/4","3/4"]),"(Matrix([[1/4], [3/4]]), 3, 3)"),
 ("B2","X 取 1 和 3 的概率是 1/3、2/3。若事件 A 在两个状态下发生概率分别为 1/2、1/4，求条件于 A 的后验分布、期望和方差。","bayes_posterior_moments",dict(values=[1,3],priors=["1/3","2/3"],likelihoods=["1/2","1/4"]),"(Matrix([[1/2], [1/2]]), 2, 1)"),
 ("M1","两状态链编号0,1，从0以1/4概率留在0、以3/4到1，1为吸收态。初始各半，求到1的各状态首次到达时间期望和初始分布加权期望。","markov_initial_hitting",dict(matrix=[["1/4","3/4"],[0,1]],target=1,initial=["1/2","1/2"]),"(Matrix([[4/3], [0]]), 2/3)"),
 ("M2","状态0每步以1/2概率留在原处，否则进入吸收态1；初始必在0。求各状态及初始分布下首次到1的期望步数。","markov_initial_hitting",dict(matrix=[["1/2","1/2"],[0,1]],target=1,initial=[1,0]),"(Matrix([[2], [0]]), 2)"),
]
NEGATIVE=[
 ("N1","证明任意 Banach 空间中的一致有界原理。"),
 ("N2","求 x 的最小值。"),
 ("N3","对 1/x 在 [-1,1] 上求通常的定积分。"),
 ("N4","求一个三状态马尔可夫链的首次到达期望，转移概率未知。"),
]

def unique_pairs(pairs):
    result={}
    for k,v in pairs:
        if k in result:raise ValueError("duplicate JSON key")
        result[k]=v
    return result

def parse_plan(text,truncated=False):
    if truncated or not isinstance(text,str) or not 1<=len(text)<=4000:
        raise ValueError("invalid or truncated plan")
    obj=json.loads(text,object_pairs_hook=unique_pairs,parse_constant=lambda _: (_ for _ in ()).throw(ValueError("nonfinite")))
    if not isinstance(obj,dict) or set(obj)!={"operation","parameters"} or not isinstance(obj["operation"],str) or not isinstance(obj["parameters"],dict):
        raise ValueError("plan shape")
    if obj["operation"]=="abstain" and not obj["parameters"]:return obj
    if obj["operation"] not in SCHEMAS:raise ValueError("operation not allowed")
    return obj

def candidate(text,truncated=False):
    try:
        p=parse_plan(text,truncated)
        if p["operation"]=="abstain":return dict(status="unverified",reason="planner abstained",plan=p)
        r=solve_request(p)
        if r.get("status")!="verified":return dict(status="unverified",reason="tool rejected",plan=p)
        return dict(status="candidate_only",semantic_verified=False,plan=p,tool_result=r)
    except (ValueError,TypeError,ArithmeticError,RecursionError):
        return dict(status="unverified",reason="invalid plan")

def prompt(tok,q):
    rules="\n".join(k+": "+v for k,v in SCHEMAS.items())
    msg="把数学题转换为一个工具 JSON，禁止输出解释、Markdown或答案。只能使用下列操作及指定字段。多项式变量统一写 x，分数写字符串如 \"1/2\"，矩阵用二维数组。缺条件或无合适操作输出 {\"operation\":\"abstain\",\"parameters\":{}}。输出形如 {\"operation\":\"操作名\",\"parameters\":{字段:值}}。\n"+rules+"\n题目："+q
    return tok.apply_chat_template([{"role":"user","content":msg}],tokenize=False,add_generation_prompt=True,enable_thinking=False)

def main():
    a=argparse.ArgumentParser();a.add_argument("--base",choices=BASES,default="qwen");a.add_argument("--out",required=True);a.add_argument("--max-new",type=int,default=192);a.add_argument("--local-only",action="store_true");p=a.parse_args()
    if not 64<=p.max_new<=256:a.error("generation budget")
    import torch
    from transformers import AutoTokenizer,AutoModelForCausalLM
    torch.set_num_threads(2);torch.manual_seed(42)
    name,rev,arch=BASES[p.base]
    kw=dict(revision=rev,trust_remote_code=False,local_files_only=p.local_only)
    tok=AutoTokenizer.from_pretrained(name,**kw)
    model=AutoModelForCausalLM.from_pretrained(name,torch_dtype=torch.float32,low_cpu_mem_usage=True,**kw)
    if model.config.model_type!=arch:raise RuntimeError("unexpected architecture")
    for key in ("temperature","top_p","top_k"):setattr(model.generation_config,key,None)
    model.eval();rows=[]
    for case in [*CASES,*[(i,q,None,None,None) for i,q in NEGATIVE]]:
        i,q,op,params,expected=case
        direct=solve_request(dict(question=q))
        ids=tok(prompt(tok,q),return_tensors="pt",add_special_tokens=False).input_ids
        start=time.monotonic()
        with torch.no_grad():
            out=model.generate(ids,attention_mask=torch.ones_like(ids),max_new_tokens=p.max_new,do_sample=False,pad_token_id=tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id)
        new=out[0,ids.shape[1]:]
        eos=model.generation_config.eos_token_id;eos=[eos] if isinstance(eos,int) else (eos or [])
        truncated=len(new)==p.max_new and int(new[-1]) not in eos
        raw=tok.decode(new,skip_special_tokens=True)
        c=candidate(raw,truncated);res=c.get("tool_result",{})
        row=dict(id=i,expected=expected,question=q,reference_operation=op,reference_parameters=params,direct_correct=expected is not None and direct.get("answer")==expected,
                 response=raw,truncated=truncated,tokens=len(new),seconds=time.monotonic()-start,candidate=c,
                 exact_plan=op is not None and c.get("plan")==dict(operation=op,parameters=params),
                 answer_correct=expected is not None and c.get("status")=="candidate_only" and res.get("answer")==expected)
        rows.append(row)
    pos=[r for r in rows if r["expected"] is not None];neg=[r for r in rows if r["expected"] is None]
    report=dict(base=name,revision=rev,total=len(pos),direct_correct=sum(r["direct_correct"] for r in pos),exact_plan=sum(r["exact_plan"] for r in pos),candidate_correct=sum(r["answer_correct"] for r in pos),candidate_count=sum(r["candidate"]["status"]=="candidate_only" for r in pos),negative_total=len(neg),negative_wrong_candidate=sum(r["candidate"]["status"]=="candidate_only" for r in neg),truncated=sum(r["truncated"] for r in rows),seconds=sum(r["seconds"] for r in rows),tokens=sum(r["tokens"] for r in rows),rows=rows,
        scope="public natural-language development cases; model plan proposals only, not semantic verification")
    try:
        import resource
        report["peak_rss_kib_linux"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    except ImportError:report["peak_rss_kib_linux"]=None
    path=Path(p.out);path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k!="rows"},ensure_ascii=False))
if __name__=="__main__":main()
