"""使用固定来源的 DeepSeek V4.1 Flash 完整解答蒸馏小学生模型。"""
import argparse
import hashlib
import itertools
import json
import random
import re
import shutil
import time
from collections import Counter, defaultdict
from pathlib import Path

from .compare import BASES
from .local_training_guard import runtime_reason
from .math_backbone_probe import terminal
from .openmath_distill import blocked_keys, evaluate, prompt, qkey
from .reasoning_curriculum import generate
from .reasoning_repair import score_response
from .reasoning_repair_data import splits
from .resource_preflight import assess, snapshot
from .training_gain import assess_gain

DATASET = "gwejgteheg/bigmath-reasoning-traces"
DATASET_REVISION = "fb6831524a320f5cf438d522b6a4a9fad3698d8c"
DATASET_SHA256 = "70cc0c5f7786ce531e344246ef7b164da22f2a5e4202ed6b88dcf0e7a06925c7"
STUDENT = "Qwen/Qwen3.5-0.8B"
STUDENT_REVISION = "2fc06364715b967f1860aea9cf38778875588b17"
STUDENTS = {
    "qwen35": (STUDENT, STUDENT_REVISION, "qwen3_5"),
    "minicpm": BASES["minicpm"],
}
CONTEXT = 768
EVAL_TOKENS = 384
EVAL_SECONDS = 55
UNSAFE_MARKUP = re.compile(r"<(?:/?think|/?analysis|/?assistant|/?tool)|<\||```", re.I)
BOXED = re.compile(r"\\boxed\{([^{}]*(?:\{[^{}]*\}[^{}]*)*)\}")


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def save(path, value):
    current = path.with_suffix(".tmp")
    current.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
    current.replace(path)


def heldout():
    proof = [dict(key=qkey(case.question), question=case.question, answer=case.answer,
                  domain=case.level, family=case.family) for case in splits()["transfer"]]
    scalar = [dict(key=qkey(row["question"]), question=row["question"], answer=row["answer"],
                   domain="university", family=row["topic"]) for row in generate("dev", 1, 20261208)
              if row["topic"] in ("number_theory", "calculus", "bayes")]
    return proof + scalar


def admit(row, blocked):
    if not isinstance(row, dict):
        return None, "schema"
    if (row.get("model"), row.get("status"), row.get("finish_reason")) != ("deepseek-flash", "ok", "stop"):
        return None, "teacher_or_finish"
    if row.get("source") not in ("math", "aops_forum"):
        return None, "source"
    q, solution, answer, topic, task = (row.get(k) for k in
                                      ("problem", "response", "gt_answer", "domain", "task_id"))
    if not all(isinstance(value, str) for value in (q, solution, answer, topic, task)):
        return None, "schema"
    q, solution, answer = q.strip(), solution.strip(), answer.strip()
    if not 30 <= len(q) <= 2000 or not 120 <= len(solution) <= 4500 or not 1 <= len(answer) <= 100:
        return None, "length"
    if UNSAFE_MARKUP.search(q) or UNSAFE_MARKUP.search(solution):
        return None, "control_markup"
    key = qkey(q)
    if key in blocked:
        return None, "blocked_or_duplicate"
    expected, observed = terminal("Answer: "+answer), terminal(solution)
    if expected is None or observed != expected:
        return None, "exact_answer"
    boxed = {value for expression in BOXED.findall(solution)
             if (value := terminal(r"\boxed{"+expression+"}")) is not None}
    if boxed - {expected} or score_response(solution, True, expected)["conflicting"]:
        return None, "conflicting_answers"
    return dict(key=key, question=q, solution=solution, answer=expected, topic=topic,
                source=row["source"], task_id=task, solution_sha256=digest(solution.encode())), None


def select(rows, blocked):
    seen = set(blocked)
    reasons = Counter()
    selected = []
    for row in rows:
        item, why = admit(row, seen)
        if why:
            reasons[why] += 1
            continue
        seen.add(item["key"])
        selected.append(item)
    return selected, reasons


def fit_examples(rows, tok, steps):
    rng = random.Random(42)
    shuffled = list(rows)
    rng.shuffle(shuffled)
    groups = defaultdict(list)
    for row in shuffled:
        prefix = tok.encode(prompt(tok, row["question"]), add_special_tokens=False)
        target = tok.encode(row["solution"], add_special_tokens=False)
        if not prefix or not target or len(prefix)+len(target)+1 > CONTEXT:
            continue
        if set(target) & set(tok.all_special_ids):
            continue
        groups[row["topic"]].append((row, prefix, target + [tok.eos_token_id]))
    # 学科轮换配额，避免只采到单一常见题型。保留完整教师解答。
    ordered = itertools.zip_longest(*(groups[name] for name in sorted(groups)))
    return list(itertools.islice((example for batch in ordered for example in batch if example), steps))


def training_stop(remaining, cases, train_only=False):
    """保守预留阶段保存和后测时间；不以软预算声称硬实时。"""
    if not isinstance(cases,int) or cases<=0:
        raise ValueError("evaluation count")
    reserve=30 if train_only else 2*cases*(EVAL_SECONDS+2)+60
    return remaining<=reserve

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data", required=True, type=Path)
    p.add_argument("--blocked", type=Path, help="官方 UGMathBench 冻结排除数据")
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--steps", type=int, choices=(32,64,96), default=64)
    p.add_argument("--student", choices=STUDENTS, default="minicpm")
    p.add_argument("--audit-only", action="store_true")
    p.add_argument("--train-only", action="store_true", help="只保存训练阶段，另行独立评测；不自动晋级")
    p.add_argument("--minutes",type=int,choices=(20,30,40),default=30)
    p.add_argument("--allow-download", action="store_true")
    args = p.parse_args()
    if not args.audit_only and args.blocked is None:
        p.error("training requires frozen benchmark exclusions")
    if args.data.stat().st_size > 50_000_000:
        raise ValueError("dataset size budget")
    raw = args.data.read_bytes()
    if digest(raw) != DATASET_SHA256:
        raise ValueError("unexpected dataset digest")
    tests = heldout()
    blocked = {r["key"] for r in tests}
    if args.blocked:
        blocked |= blocked_keys(args.blocked)
    rows, rejected = select((json.loads(line) for line in raw.splitlines() if line.strip()), blocked)
    args.out.mkdir(parents=True, exist_ok=False)
    student, revision, architecture = STUDENTS[args.student]
    report = dict(status="audited", dataset=DATASET, dataset_revision=DATASET_REVISION,
                  dataset_sha256=DATASET_SHA256, dataset_license="MIT", parent_license="Apache-2.0",
                  teacher="DeepSeek V4.1 Flash (generated September 2026; API alias deepseek-flash)",
                  teacher_snapshot="upstream dataset attribution, no independently attested checkpoint SHA",
                  student=student, student_revision=revision, admitted=len(rows),
                  rejections=dict(rejected), topics=dict(Counter(r["topic"] for r in rows)),
                  blocked=len(blocked), promotion="not_approved",
                  scope="complete published final derivation, exact rational answer agreement; proof not certified")
    save(args.out/"metrics.json", report)
    print(json.dumps(dict(phase="audit", **report)), flush=True)
    if args.audit_only:
        return

    import torch
    from peft import LoraConfig, get_peft_model
    from transformers import AutoModelForCausalLM, AutoModelForImageTextToText, AutoTokenizer
    torch.set_num_threads(2)
    torch.set_num_interop_threads(1)
    torch.manual_seed(42)
    deadline = time.monotonic()+args.minutes*60
    if not assess(*snapshot(), planned_gib=7)["allowed"]:
        raise RuntimeError("CPU memory preflight")

    def check():
        reason = runtime_reason(args.out)
        if reason or time.monotonic() >= deadline:
            raise RuntimeError(reason or "session time budget")

    check()
    kw = dict(revision=revision, trust_remote_code=False, local_files_only=not args.allow_download)
    tok = AutoTokenizer.from_pretrained(student, **kw)
    loader = AutoModelForImageTextToText if args.student == "qwen35" else AutoModelForCausalLM
    base = loader.from_pretrained(student, dtype=torch.bfloat16, low_cpu_mem_usage=True, **kw)
    if base.config.model_type != architecture or tok.eos_token_id is None:
        raise ValueError("unexpected student architecture or tokenizer")
    for name in ("temperature","top_p","top_k"):
        setattr(base.generation_config, name, None)
    fit = fit_examples(rows, tok, args.steps)
    if len(fit) != args.steps:
        raise RuntimeError("insufficient complete context-fitting teacher solutions")
    save(args.out/"manifest.json",
         dict(train=[{k:r[k] for k in ("key","topic","source","task_id","solution_sha256")}
                     | {"target_tokens":len(s)} for r,_,s in fit],
              heldout=tests, context=CONTEXT, eval_tokens=EVAL_TOKENS, seed=42, steps=args.steps,
              train_only=args.train_only,minutes=args.minutes))
    model = get_peft_model(base, LoraConfig(task_type="CAUSAL_LM", r=8, lora_alpha=16,
                                           lora_dropout=0,
                                           target_modules=["q_proj","v_proj"]))
    params = [param for param in model.parameters() if param.requires_grad]
    opt = torch.optim.AdamW(params, lr=5e-5)
    model.train()
    logs = []
    start = time.monotonic()
    last_stage=None
    def stage_save():
        nonlocal last_stage
        # 仅在安全步骤完成后写入新目录；保留前一个完整阶段。
        stage=args.out/("stage-%04d"%len(logs))
        tmp=args.out/(".stage-%04d.tmp"%len(logs))
        tmp.mkdir()
        model.save_pretrained(tmp/"adapter",safe_serialization=True)
        weight=digest((tmp/"adapter/adapter_model.safetensors").read_bytes())
        meta=dict(status="trained_not_evaluated",student=STUDENT,student_revision=STUDENT_REVISION,
                  steps=len(logs),target_tokens=sum(r["target_tokens"] for r in logs),
                  weight_sha256=weight,training_seconds=time.monotonic()-start,promotion="not_approved")
        save(tmp/"steps.json",logs)
        save(tmp/"metrics.json",meta)
        tmp.rename(stage)
        last_stage=stage
        report.update(**meta,latest_stage=stage.name)
        save(args.out/"metrics.json",report)
        print(json.dumps(dict(phase="checkpoint",**meta)),flush=True)

    for row, prefix, target in fit:
        if runtime_reason(args.out) or training_stop(deadline-time.monotonic(),len(tests),args.train_only):
            break
        started = time.monotonic()
        ids = torch.tensor([prefix+target])
        labels = torch.tensor([[-100]*len(prefix)+target])
        opt.zero_grad(set_to_none=True)
        loss = model(input_ids=ids, labels=labels, use_cache=False).loss
        if not torch.isfinite(loss):
            raise RuntimeError("nonfinite loss")
        loss.backward()
        torch.nn.utils.clip_grad_norm_(params, 1.0, error_if_nonfinite=True)
        opt.step()
        logs.append(dict(key=row["key"], target_tokens=len(target), loss=float(loss.detach()),
                         seconds=time.monotonic()-started))
        print(json.dumps(dict(phase="train", step=len(logs), **logs[-1])), flush=True)
        if runtime_reason(args.out):
            break
        if len(logs)%2==0:
            stage_save()
    if not logs:
        report.update(status="no_update_within_budget",steps=0)
        save(args.out/"metrics.json",report)
        raise RuntimeError("no training updates within bounded session")
    if not runtime_reason(args.out) and (last_stage is None or report.get("steps")!=len(logs)):
        stage_save()
    if last_stage is None:
        raise RuntimeError("no safe complete stage")
    if runtime_reason(args.out):
        # 不在资源不足时复制权重或继续评测，阶段目录仍可审计。
        raise RuntimeError("resource guard after completed updates; saved stage retained")
    adapter=args.out/"adapter"
    shutil.copytree(last_stage/"adapter",adapter)
    # 仅将真正保存的更新纳入顶层记录。
    save(args.out/"steps.json",logs[:report["steps"]])
    save(args.out/"metrics.json",report)
    if args.train_only:
        print(json.dumps(dict(phase="train_only",**report)),flush=True)
        return
    if report["steps"]!=len(logs):
        raise RuntimeError("unsaved updates; no paired evaluation of different weights")

    def score(label):
        scored = []
        for case in tests:
            check()
            row = evaluate(model, tok, [case], EVAL_TOKENS, min(EVAL_SECONDS,max(.1,deadline-time.monotonic())), retain_response=True)["rows"][0]
            row.update(domain=case["domain"],family=case["family"],complete=not row["truncated"],
                       **score_response(row["response"], not row["truncated"], case["answer"]))
            scored.append(row)
            save(args.out/f"{label}.json", scored)
        return scored

    with model.disable_adapter():
        before = score("before")
    after = score("after")
    report["gate"] = assess_gain(before, after, [r["key"] for r in tests])
    report["status"] = "evaluated" if len(logs)==args.steps else "partial_updates_evaluated"
    try:
        import resource
        report["peak_rss_kib_linux"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    except ImportError:
        report["peak_rss_kib_linux"] = None
    save(args.out/"metrics.json", report)
    print(json.dumps(dict(phase="report", **report)), flush=True)


if __name__ == "__main__":
    main()
