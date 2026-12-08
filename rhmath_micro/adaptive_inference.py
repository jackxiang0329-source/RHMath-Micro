"""无答案泄漏的分级推理试验：短答先行、异常才重算，计入所有开销；非正确性验证器。"""
import argparse,hashlib,json,time
from pathlib import Path
from .gguf_bench import BASE,BASE_REVISION,ENGINE_REVISION,Server,validate_model,sha,prompt,summary
from .reasoning_repair import score_response,write
from .reasoning_repair_data import splits
from .training_gain import assess_gain

TOTAL_TOKENS=384
TOTAL_SECONDS=60
FAST_TOKENS=96
FAST_SECONDS=15

def deep_prompt(q):
    return ("<|im_start|>system\nYou are a helpful assistant.<|im_end|>\n<|im_start|>user\n"+q+
            "\nFirst line: Answer: <exact integer or fraction>. Then prove the result using the necessary assumptions and key mathematical steps. "
            "Check domain restrictions, exceptions and the final conclusion. Do not repeat the question.<|im_end|>\n<|im_start|>assistant\nAnswer:")

def retry_reason(row):
    """只观察生成文本及完成状态；故意不读取参考答案、correct或answer_correct。"""
    complete=row["complete"];raw=row["response"]
    obs=score_response(raw,complete,"0")
    if obs["conflicting"]:return "contradictory_answer"
    if not complete:return "unfinished"
    if obs["parsed"] is None:return "missing_exact_answer"
    # 格式可解析、EOS不保证答案或证明正确；不把它当作验证器。
    return None

def run_policy(case,generate,clock=time.monotonic):
    start=clock()
    first=generate(case,rendered=prompt(case.question),max_new=FAST_TOKENS,max_seconds=FAST_SECONDS)
    reason=retry_reason(first)
    attempts=[first]
    left_tokens=TOTAL_TOKENS-first["tokens"]
    left_seconds=TOTAL_SECONDS-(clock()-start)
    if reason and left_tokens>0 and left_seconds>=1:
        attempts.append(generate(case,rendered=deep_prompt(case.question),max_new=left_tokens,max_seconds=left_seconds))
    final=dict(attempts[-1])
    final.update(tokens=sum(r["tokens"] for r in attempts),seconds=clock()-start,
        decode_seconds=sum(r["decode_seconds"] for r in attempts),ttft_seconds=first["ttft_seconds"],
        retry_reason=reason,attempt_count=len(attempts),attempts=attempts,
        selected_attempt=len(attempts),fast_accepted=reason is None)
    return final

def comparison(fixed,adaptive,keys):
    gate=assess_gain(fixed,adaptive,keys)
    a,b=summary(fixed),summary(adaptive)
    old={r["key"]:r for r in fixed};new={r["key"]:r for r in adaptive}
    lost=[k for k in keys if k in old and k in new and old[k]["answer_correct"] and not new[k]["answer_correct"]]
    if lost and gate["decision"]!="incomplete":
        gate["decision"]="reject_regression";gate["reasons"].append("answer_only_correctness_lost")
    return dict(gate=gate,fixed=a,adaptive=b,answer_only_lost=lost,
        retries=sum(r["attempt_count"]>1 for r in adaptive),
        incorrect_fast_accepts=sum(r["fast_accepted"] and not r["answer_correct"] for r in adaptive),
        total_attempts=sum(r["attempt_count"] for r in adaptive),promotion="not_approved",
        scope="same Q4 model, fixed deep vs staged prompt; cumulative token/time cost; soft wall limit, no correctness oracle or proof certification")

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--server",type=Path,required=True)
    p.add_argument("--q4",type=Path,required=True);p.add_argument("--manifest",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True);p.add_argument("--threads",type=int,choices=(2,4),default=2)
    a=p.parse_args();m=json.loads(a.manifest.read_text(encoding="utf-8"))
    if (m.get("base"),m.get("revision"),m.get("engine_revision"))!=(BASE,BASE_REVISION,ENGINE_REVISION):raise ValueError("source identity")
    exe=a.server.resolve()
    if not exe.is_file() or sha(exe)!=m["server_sha256"]:raise ValueError("server identity")
    model=validate_model(a.q4,m["q4_sha256"])
    cases=splits()["transfer"]+splits()["select"][:3];keys=[c.key for c in cases]
    if len(keys)!=len(set(keys)):raise ValueError("duplicate cases")
    a.out.mkdir(parents=True,exist_ok=False)
    write(a.out/"manifest.json",dict(source=m,threads=a.threads,keys=keys,seed=42,total_tokens=TOTAL_TOKENS,total_seconds=TOTAL_SECONDS,
        fast_tokens=FAST_TOKENS,fast_seconds=FAST_SECONDS,context=1024,
        prompt_digests={c.key:[hashlib.sha256(fn(c.question).encode()).hexdigest() for fn in (prompt,deep_prompt)] for c in cases}))
    rows={"fixed":[],"adaptive":[]}
    report=dict(status="partial",promotion="not_approved");write(a.out/"metrics.json",report)
    deadline=time.monotonic()+25*60
    with Server(exe,model,a.out,a.threads,deadline) as server:
        for i,c in enumerate(cases):
            # 同一进程按题交替组顺序；每次请求禁prompt cache。
            for arm in (("fixed","adaptive") if i%2==0 else ("adaptive","fixed")):
                row=(server.generate(c,rendered=deep_prompt(c.question),max_new=TOTAL_TOKENS,max_seconds=TOTAL_SECONDS)
                     if arm=="fixed" else run_policy(c,server.generate))
                rows[arm].append(row);write(a.out/(arm+".json"),rows[arm])
                print(json.dumps(dict(arm=arm,key=c.key,correct=row["correct"],answer_correct=row["answer_correct"],
                    complete=row["complete"],tokens=row["tokens"],seconds=row["seconds"],attempts=row.get("attempt_count",1))),flush=True)
        report.update(status="evaluated_development",peak_rss_bytes=server.peak,load_seconds=server.load_seconds,
            **comparison(rows["fixed"],rows["adaptive"],keys))
    write(a.out/"metrics.json",report);print(json.dumps(report),flush=True)
if __name__=="__main__":main()
