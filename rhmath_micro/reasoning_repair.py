"""CPU 底座对照与真实错误定向 LoRA。迁移题只用于评测。"""
import argparse
import hashlib
import json
import math
import multiprocessing
import random
import re
import time
from fractions import Fraction
from pathlib import Path

from .local_training_guard import runtime_reason
from .math_backbone_probe import MODELS, RATIONAL, terminal
from .reasoning_repair_data import serialise, splits
from .resource_preflight import assess, snapshot
from .training_gain import assess_gain


BASES = {
    "qwen": (*MODELS["qwen"], "Apache-2.0"),
    "math": (*MODELS["math"], "Apache-2.0"),
    "scaler": ("agentica-org/DeepScaleR-1.5B-Preview",
               "e3f524ce413a296b4d388e7560dd5c82c1c56725", "qwen2", "MIT"),
}
MAX_NEW = 192
MAX_CONTEXT = 512
ANSWER_PREFIX = "Answer:"
INLINE_ANSWER = re.compile(r"^Answer:\s*\$?(" + RATIONAL + r")\$?(?=\s*[.!。](?:\s|$))", re.I)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def write(path, value):
    raw = json.dumps(value, sort_keys=True, indent=2, ensure_ascii=False).encode()
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(raw)
    tmp.replace(path)
    return digest(raw)


def prompt(tokenizer, question):
    messages = [{"role": "user", "content": question + "\nFirst line: Answer: <exact integer or fraction>. "
                 "Then give the key justification in at most three short sentences. "
                 "Omit headings and do not repeat the question."}]
    rendered = tokenizer.apply_chat_template(messages, tokenize=False,
                                              add_generation_prompt=True, enable_thinking=False)
    return rendered + ANSWER_PREFIX


def score_response(response, complete, answer):
    first, newline, _ = response.lstrip().partition("\n")
    first = first.replace("Answer: Answer:", "Answer:", 1)
    inline = INLINE_ANSWER.match(first)
    if inline and (newline or complete or inline.end() + 1 < len(first)):
        value = terminal(f"Answer: {inline[1]}")
    else:
        value = terminal(first) if newline or complete else None
    final_value = terminal(response) if complete else None
    conflicting = value is not None and final_value is not None and value != final_value
    value = None if conflicting else value or final_value
    answer_correct = value is not None and Fraction(value) == Fraction(answer)
    return dict(parsed=value, answer_correct=answer_correct, conflicting=conflicting,
                correct=bool(complete and answer_correct))


def summarise(rows):
    timings = sorted(row["seconds"] for row in rows)
    data = dict(n=len(rows), correct=sum(row["correct"] for row in rows),
                answer_correct=sum(row["answer_correct"] for row in rows),
                conflicting=sum(row["conflicting"] for row in rows),
                incomplete=sum(not row["complete"] for row in rows),
                parsed=sum(row["parsed"] is not None for row in rows),
                seconds=sum(timings), tokens=sum(row["tokens"] for row in rows))
    if timings:
        data["p50_seconds"] = timings[math.ceil(len(timings)*.50)-1]
        data["p95_seconds"] = timings[math.ceil(len(timings)*.95)-1]
    return data


def only_errors(train, attempts):
    """只选已给出错误数值的训练题。证明截断不抹去已换行的答案。"""
    index = {case.key: case for case in train}
    keys = [row["key"] for row in attempts]
    if len(set(keys)) != len(keys) or not set(keys) <= index.keys():
        raise ValueError("training attempt identity mismatch")
    return [index[row["key"]] for row in attempts
            if row["parsed"] is not None and not row["answer_correct"]]


def choose(reports, expected):
    if not reports or any(report["n"] != expected for report in reports.values()):
        raise ValueError("incomplete base comparison")
    if not any(report["parsed"] for report in reports.values()):
        raise ValueError("no candidate produced a scorable answer")
    return min(reports, key=lambda name: (-reports[name]["correct"],
                                         -reports[name]["answer_correct"],
                                         reports[name]["incomplete"], reports[name]["seconds"]))


def verified_rows(folder, name, cases, expected=None):
    """恢复公开归档的逐题记录，重新核对题目和答案评分。"""
    rows = json.loads((folder/f"{name}.json").read_text(encoding="utf-8"))
    refs = {case.key: case for case in cases}
    keys = [r["key"] for r in rows]
    if len(keys) != len(set(keys)) or not set(keys) <= refs.keys() or (
        expected is not None and keys != expected
    ):
        raise ValueError(f"archive question mismatch: {name}")
    for row in rows:
        case = refs[row["key"]]
        scores = score_response(row["response"], row["complete"], case.answer)
        if any(scores[field] != row[field] for field in scores) or (
            row["domain"], row["family"]
        ) != (case.level, case.family):
            raise ValueError(f"archive score mismatch: {name}/{case.key}")
        if type(row["complete"]) is not bool or not 0 <= row["tokens"] <= MAX_NEW or (
            not math.isfinite(row["seconds"]) or row["seconds"] < 0
        ):
            raise ValueError(f"archive measurement mismatch: {name}/{case.key}")
    return rows


class Experiment:
    def __init__(self, out, minutes, allow_download):
        self.out = out
        self.deadline = time.monotonic() + minutes*60
        self.allow_download = allow_download

    def check(self):
        reason = runtime_reason(self.out)
        if reason:
            raise RuntimeError(reason)
        if time.monotonic() >= self.deadline:
            raise RuntimeError("session time budget")

    def load(self, key):
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
        self.check()
        required = 5 if key == "qwen" else 7
        if not assess(*snapshot(), planned_gib=required)["allowed"]:
            raise RuntimeError(f"preflight rejected: {key}")
        name, revision, arch, _ = BASES[key]
        params = dict(revision=revision, trust_remote_code=False,
                      local_files_only=not self.allow_download)
        start = time.monotonic()
        tok = AutoTokenizer.from_pretrained(name, **params)
        if key == "scaler":
            # 用固定上游 tokenizer.json 的原始 ByteLevel 解码器。
            from tokenizers import Tokenizer
            from transformers.utils.hub import cached_file
            tok.backend_tokenizer.decoder = Tokenizer.from_file(
                cached_file(name, "tokenizer.json", revision=revision,
                            local_files_only=not self.allow_download)
            ).decoder
        model = AutoModelForCausalLM.from_pretrained(name, dtype=torch.bfloat16,
                                                     low_cpu_mem_usage=True, **params)
        if model.config.model_type != arch or tok.eos_token_id is None:
            raise ValueError("architecture or tokenizer EOS mismatch")
        for field in ("temperature", "top_p", "top_k"):
            setattr(model.generation_config, field, None)
        return model, tok, time.monotonic()-start

    def evaluate(self, model, tok, cases, label):
        import torch
        model.eval()
        rows = []
        eos = model.generation_config.eos_token_id
        eos = {eos} if isinstance(eos, int) else set(eos or [])
        if not eos:
            raise ValueError("missing model EOS")
        for case in cases:
            self.check()
            ids = tok(prompt(tok, case.question), return_tensors="pt",
                      add_special_tokens=False).input_ids
            if ids.shape[1] + MAX_NEW > MAX_CONTEXT:
                raise ValueError("evaluation context budget")
            started = time.monotonic()
            with torch.inference_mode():
                seq = model.generate(ids, attention_mask=torch.ones_like(ids), use_cache=True,
                                     max_new_tokens=MAX_NEW, do_sample=False,
                                     max_time=min(45, max(.1, self.deadline-time.monotonic())),
                                     pad_token_id=tok.pad_token_id if tok.pad_token_id is not None
                                     else tok.eos_token_id)
            seconds = time.monotonic()-started
            generated = seq[0, ids.shape[1]:].tolist()
            raw = ANSWER_PREFIX + tok.decode(generated, skip_special_tokens=True)
            complete = bool(generated and generated[-1] in eos)
            row = dict(key=case.key, domain=case.level, family=case.family,
                       complete=complete, tokens=len(generated), seconds=seconds,
                       response=raw, **score_response(raw, complete, case.answer))
            rows.append(row)
            write(self.out/f"{label}.json", rows)
            print(json.dumps(dict(phase=label, key=case.key, correct=row["correct"],
                                  parsed=row["parsed"], complete=complete,
                                  tokens=len(generated), seconds=round(seconds, 2))), flush=True)
        return rows

    def train(self, model, tok, errors, reserve):
        import torch
        from peft import LoraConfig, get_peft_model
        fit = []
        for case in errors:
            prefix = tok.encode(prompt(tok, case.question), add_special_tokens=False)
            target = tok.encode(f" {case.answer}\n{case.proof}",
                                add_special_tokens=False)+[tok.eos_token_id]
            if len(prefix)+len(target) <= MAX_CONTEXT:
                fit.append((case, prefix, target))
        if not fit:
            return model, []
        model = get_peft_model(model, LoraConfig(task_type="CAUSAL_LM", r=8, lora_alpha=16,
                                               lora_dropout=0, target_modules=["q_proj", "v_proj"]))
        model.train()
        params = [p for p in model.parameters() if p.requires_grad]
        opt = torch.optim.AdamW(params, lr=5e-5)
        results = []
        for case, prefix, target in fit:
            self.check()
            if self.deadline-time.monotonic() < reserve:
                break
            start = time.monotonic()
            ids = torch.tensor([prefix+target])
            labels = torch.tensor([[-100]*len(prefix)+target])
            opt.zero_grad(set_to_none=True)
            loss = model(input_ids=ids, labels=labels, use_cache=False).loss
            if not torch.isfinite(loss):
                raise RuntimeError("nonfinite training loss")
            loss.backward()
            torch.nn.utils.clip_grad_norm_(params, 1.0, error_if_nonfinite=True)
            opt.step()
            row = dict(key=case.key, tokens=len(target), loss=float(loss.detach()),
                       seconds=time.monotonic()-start)
            results.append(row)
            write(self.out/"steps.json", results)
            print(json.dumps(dict(phase="train", step=len(results), **row)), flush=True)
        return model, results


def peak_memory():
    try:
        import resource
        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    except ImportError:
        return None


def screen_candidate(out, deadline, allow_download, key):
    import torch
    torch.manual_seed(42)
    torch.set_num_threads(2)
    exp = Experiment(out, 30, allow_download)
    exp.deadline = deadline
    model, tok, load_seconds = exp.load(key)
    rows = exp.evaluate(model, tok, splits()["select"], "select-"+key)
    write(out/f"screen-{key}.json",
          dict(**summarise(rows), load_seconds=load_seconds, peak_rss_kib_linux=peak_memory()))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", required=True)
    p.add_argument("--minutes", type=int, choices=range(10, 31), default=25)
    p.add_argument("--allow-download", action="store_true")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--screen-only", action="store_true", help="完成选模与错误采集后归档")
    mode.add_argument("--reuse-screen", type=Path, help="复用上次公开选模与训练题生成归档")
    a = p.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=False)
    groups = splits()
    manifest = {name: write(out/f"data-{name}.json", serialise(rows)) for name, rows in groups.items()}
    settings = dict(data_sha256=manifest, models=BASES, dtype="bfloat16",
                    max_new=MAX_NEW, max_context=MAX_CONTEXT, seed=42, threads=2,
                    learning_rate=5e-5, protocol="answer-first, consistent exact answer")
    write(out/"manifest.json", dict(**settings, minutes=a.minutes,
                                   screening_reused=bool(a.reuse_screen)))
    exp = Experiment(out, a.minutes, a.allow_download)
    reports = {}
    if a.reuse_screen:
        src = a.reuse_screen
        archive = json.loads((src/"manifest.json").read_text(encoding="utf-8"))
        if any(archive.get(k) != v for k, v in json.loads(json.dumps(settings)).items()):
            raise ValueError("archive configuration mismatch")
        for split_name, expected in manifest.items():
            if digest((src/f"data-{split_name}.json").read_bytes()) != expected:
                raise ValueError(f"archive data mismatch: {split_name}")
        refs = [case.key for case in groups["select"]]
        screening = json.loads((src/"selection.json").read_text(encoding="utf-8"))
        for key in BASES:
            rows = verified_rows(src, "select-"+key, groups["select"], refs)
            reports[key] = screening[key]
            if any(reports[key][field] != value for field, value in summarise(rows).items()):
                raise ValueError(f"archive summary mismatch: {key}")
            write(out/f"select-{key}.json", rows)
    else:
        worker = multiprocessing.get_context("spawn")
        for key in BASES:
            exp.check()
            process = worker.Process(target=screen_candidate,
                                     args=(out, exp.deadline, a.allow_download, key))
            process.start()
            process.join(timeout=max(0, exp.deadline-time.monotonic()))
            if process.is_alive():
                process.terminate()
                process.join()
                raise RuntimeError(f"screening time budget: {key}")
            if process.exitcode:
                raise RuntimeError(f"screening failed: {key} ({process.exitcode})")
            reports[key] = json.loads((out/f"screen-{key}.json").read_text(encoding="utf-8"))
            write(out/"selection.json", reports)
            print(json.dumps(dict(phase="selection", model=key, **reports[key])), flush=True)
    write(out/"selection.json", reports)
    winner = choose(reports, len(groups["select"]))
    report = dict(winner=winner, selection=reports, status="partial",
                  promotion="not_approved", scope="pure model; final answer score; proof review separate")
    write(out/"metrics.json", report)
    import torch
    torch.manual_seed(42)
    torch.set_num_threads(2)
    model, tok, _ = exp.load(winner)
    training = list(groups["train"])
    random.Random(42).shuffle(training)
    if a.reuse_screen:
        if json.loads((a.reuse_screen/"metrics.json").read_text(encoding="utf-8"))["winner"] != winner:
            raise ValueError("archive winner mismatch")
        attempts = verified_rows(a.reuse_screen, "mine", training, [case.key for case in training[:12]])
        write(out/"mine.json", attempts)
    else:
        attempts = exp.evaluate(model, tok, training[:12], "mine")
    errors = only_errors(training, attempts)
    report.update(mined=summarise(attempts), confirmed_errors=[row.key for row in errors])
    if a.screen_only:
        report["status"] = "screened"
    elif not errors:
        report["status"] = "insufficient_confirmed_errors"
    else:
        holdout = groups["transfer"] + groups["select"]
        before = exp.evaluate(model, tok, groups["transfer"], "before-transfer")
        before += json.loads((out/f"select-{winner}.json").read_text(encoding="utf-8"))
        write(out/"before.json", before)
        reserve = 1.4*sum(row["seconds"] for row in before)+25
        model, steps = exp.train(model, tok, errors[:6], reserve)
        report.update(steps=len(steps), target_tokens=sum(row["tokens"] for row in steps),
                      training_seconds=sum(row["seconds"] for row in steps))
        if not steps:
            report["status"] = "no_update_within_budget"
        else:
            model.save_pretrained(out/"adapter", safe_serialization=True)
            report["weight_sha256"] = digest((out/"adapter/adapter_model.safetensors").read_bytes())
            after = exp.evaluate(model, tok, holdout, "after")
            report["status"] = "evaluated_development"
            for name in ("select", "transfer"):
                keys = [case.key for case in groups[name]]
                result = assess_gain([r for r in before if r["key"] in keys],
                                     [r for r in after if r["key"] in keys], keys)
                if a.reuse_screen and name == "select" and result["decision"] == "speed_candidate":
                    result["decision"] = "no_demonstrated_gain"
                    result["reasons"].append("selection timings from different runs")
                report[name] = result
    report["peak_rss_kib_linux"] = peak_memory()
    write(out/"metrics.json", report)
    print(json.dumps(dict(phase="report", **report), ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
