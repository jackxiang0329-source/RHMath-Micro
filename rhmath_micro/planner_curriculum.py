"""原创新题面与精确计划监督；既有开发题和外部证明题不得作为训练数据。"""
import hashlib,json,random
from .academic_planner import CASES,NEGATIVE,SCHEMAS
from .solve import solve_request

def key(obj):
    return hashlib.sha256(json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def generate(per_topic=12,seed=827):
    if type(per_topic)is not int or not 1<=per_topic<=32:raise ValueError("training budget")
    rng=random.Random(seed);rows=[];seen_questions={q for _,q,*_ in CASES}|{q for _,q in NEGATIVE}
    seen_plans={key(dict(operation=o,parameters=p)) for _,_,o,p,_ in CASES}
    def add(q,o,p):
        plan=dict(operation=o,parameters=p);k=key(plan)
        if q in seen_questions or (o!="abstain" and k in seen_plans):return False
        if o!="abstain":
            r=solve_request(plan)
            if r.get("status")!="verified":raise RuntimeError("invalid generated training plan")
            seen_plans.add(k)
        seen_questions.add(q)
        rows.append(dict(question=q,plan=plan,question_sha256=hashlib.sha256(q.encode()).hexdigest(),plan_sha256=k,source="original_verified_schema"))
        return True
    for op in SCHEMAS:
        n=0
        while n<per_topic:
            i=rng.randint(4,22);j=rng.randint(2,9);k=rng.randint(3,12)
            if op=="polynomial_integral":
                expr=f"{j}*x^2+{k}*x+{i}"
                p=dict(expr=expr,a=i,b=i+2)
                q=f"已知 f(x)={expr}，计算 f 在区间 [{i},{i+2}] 上的积分。"
                if n%2:q=f"把 {expr} 对 x 积分，下限 {i}，上限 {i+2}，求积分值。"
            elif op=="rational_residue":
                p=dict(numerator=f"x+{j}",denominator=f"(x-{i})^2",point=i)
                q=f"设复变量函数 f(z)=(z+{j})/(z-{i})^2，求其在极点 z={i} 的留数。"
                if n%2:q=f"复分析题：在点 {i} 计算有理函数 (z+{j})/(z-{i})^2 的留数。"
            elif op=="linear_system":
                a,b=i,j
                p=dict(matrix=[[k,1],[1,-1]],rhs=[k*a+b,a-b])
                q=f"实未知量 x,y 满足 {k}*x+y={k*a+b} 和 x-y={a-b}，求 (x,y)。"
                if n%2:q=f"同时满足方程 {k}*x+y={k*a+b}、x-y={a-b} 的实数 x 和 y 是什么？"
            elif op=="least_squares_prediction":
                p=dict(matrix=[[1,0],[1,1],[1,2]],rhs=[i,i+j,i+2*j+1],predict=[[1,k]])
                q=f"观测点为 (0,{i}),(1,{i+j}),(2,{i+2*j+1})，拟合带截距的直线，求截距斜率、x={k} 的预测及残差平方和。"
                if n%2:q=f"对三个数据 (0,{i})、(1,{i+j})、(2,{i+2*j+1}) 作线性最小二乘 y=a+b*x，给出 a,b、在 {k} 处的预测和 SSE。"
            elif op=="bayes_posterior_moments":
                p=dict(values=[i,i+j],priors=["1/2","1/2"],likelihoods=["1/3","2/3"])
                q=f"X 等可能取 {i} 和 {i+j}，事件 B 在这两个状态的条件概率分别是 1/3、2/3，求观察 B 后的分布、期望及方差。"
                if n%2:q=f"变量的两种取值为 {i},{i+j}，先验各半，似然依次 1/3 与 2/3，计算后验概率及其均值方差。"
            else:
                # 分数用最简字符串，避免训练目标存在任意表示。
                p=dict(matrix=[[f"1/{i}",f"{i-1}/{i}"],[0,1]],target=1,initial=["1/2","1/2"] if n%2 else [1,0])
                ini="初始状态均匀" if n%2 else "初始状态为0"
                q=f"两状态马尔可夫链中，状态0以 1/{i} 留在0，否则到吸收态1；{ini}。求各状态到1的首次到达期望步数及初始分布下的期望。"
            if add(q,op,p):n+=1
    for i in range(per_topic*2):
        q=(
            f"证明任意赋范空间中第 {i+2} 个有界线性算子的谱性质，未给定算子。",
            f"已知马尔可夫链有 {i+3} 个状态但没有转移概率，求首次到达期望。",
            f"求函数 x^{i+2} 的定积分，未给出积分上下限。",
            f"求随机变量取值 {i+1} 与 {i+3} 的后验方差，未给出先验和似然。",
        )[i%4]
        if not add(q,"abstain",{}):raise RuntimeError("negative duplicate")
    rng.shuffle(rows)
    return rows
