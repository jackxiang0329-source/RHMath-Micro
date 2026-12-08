"""受控 Lean 证明搜索：可信定理陈述、固定策略白名单、逐候选内核检查。"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import time

# 仅开发集，不用于训练；结论均为全称一般命题，不是数值代入。
TASKS={
 "P01": ("整数次序","(a b c : Int) (h1 : a ≤ b) (h2 : b ≤ c) : a ≤ c"),
 "P02": ("线性不等式","(a b : Int) (h : a ≤ b) : 3*a+2 ≤ 3*b+2"),
 "P03": ("整数奇偶","(a b : Int) : ∃ k : Int, 2*a+2*b = 2*k"),
 "P04": ("整数整除","(a b : Int) : 3 ∣ 3*a+3*b"),
 "P05": ("乘积非负","(a b : Int) (ha : 0 ≤ a) (hb : 0 ≤ b) : 0 ≤ a*b"),
 "P06": ("整数交换律","(a b : Int) : a*b = b*a"),
 "P07": ("整数分配律","(a b c : Int) : a*(b+c) = a*b+a*c"),
 "P08": ("列表恒等式","(xs : List Int) : xs ++ [] = xs"),
 "P09": ("自然数消去","(a b : Nat) (h : a+7=b+7) : a=b"),
 "P10": ("路径势函数","(a b c d w1 w2 w3 : Int) (h1 : b-a ≤ w1) (h2 : c-b ≤ w2) (h3 : d-c ≤ w3) : d-a ≤ w1+w2+w3"),
 "P11": ("非线性代数","(a b c : Int) : (a+b)*c = a*c+b*c"),
 "P12": ("自然数加法","(a b : Nat) : a+b=b+a"),
}
# 固定 ID 对应固定源代码。任何外部输入只允许任务及策略 ID。
STRATEGIES={
 "omega":"omega",
 "simp":"simp",
 "rfl":"rfl",
 "simp_all":"simp_all",
 "witness_sum":"refine ⟨a+b, ?_⟩\n  omega",
 "mul_nonneg":"exact Int.mul_nonneg ha hb",
 "mul_comm":"exact Int.mul_comm a b",
 "mul_add":"exact Int.mul_add a b c",
 "add_mul":"exact Int.add_mul a b c",
 "nat_add_comm":"exact Nat.add_comm a b",
}
DEFAULT_ORDER=tuple(STRATEGIES)

def source(task,strategy):
    if task not in TASKS or strategy not in STRATEGIES:
        raise ValueError("unknown trusted task or strategy ID")
    return "import Lean\nset_option maxHeartbeats 200000\n"+f"theorem verified_goal {TASKS[task][1]} := by\n  {STRATEGIES[strategy]}\n#print axioms verified_goal\n"

def check(task,strategy,lean="lean",timeout=8):
    code=source(task,strategy)
    with tempfile.TemporaryDirectory(prefix="rhmath-lean-") as d:
        path=Path(d)/"Proof.lean";path.write_text(code,encoding="utf-8")
        start=time.monotonic()
        try:
            p=subprocess.run([lean,str(path)],capture_output=True,text=True,timeout=timeout,check=False)
            log=(p.stdout+p.stderr)[-12000:]
            accepted=(p.returncode==0 and "sorryAx" not in log and "declaration uses 'sorry'" not in log and "verified_goal" in log)
            return dict(strategy=strategy,accepted=accepted,returncode=p.returncode,seconds=time.monotonic()-start,log=log,sha256=hashlib.sha256(code.encode()).hexdigest())
        except subprocess.TimeoutExpired:
            return dict(strategy=strategy,accepted=False,returncode=None,seconds=time.monotonic()-start,log="timeout",sha256=hashlib.sha256(code.encode()).hexdigest())

def search(task,order=DEFAULT_ORDER,max_candidates=10,checker=check):
    if task not in TASKS or type(max_candidates) is not int or not 1<=max_candidates<=len(STRATEGIES): raise ValueError("invalid search budget")
    if not isinstance(order,(list,tuple)) or len(order)>len(STRATEGIES) or any(x not in STRATEGIES for x in order) or len(set(order))!=len(order): raise ValueError("invalid strategy sequence")
    attempts=[]
    for sid in order[:max_candidates]:
        result=checker(task,sid)
        attempts.append(result)
        if result["accepted"]:
            return dict(task=task,topic=TASKS[task][0],status="kernel_verified",proof_strategy=sid,attempts=attempts)
    return dict(task=task,topic=TASKS[task][0],status="unverified",proof_strategy=None,attempts=attempts)

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",default="artifacts/proof-search.json")
    p.add_argument("--max-candidates",type=int,default=10)
    a=p.parse_args()
    rows=[search(task,max_candidates=a.max_candidates) for task in TASKS]
    report=dict(total=len(rows),verified=sum(r["status"]=="kernel_verified" for r in rows),attempts=sum(len(r["attempts"]) for r in rows),rows=rows,
        scope="trusted general theorem statements, enumerated tactics only; pure symbolic search, not neural model ability or olympiad proof")
    path=Path(a.out);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k!="rows"},ensure_ascii=False))
if __name__=="__main__":main()
