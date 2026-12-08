"""教师蒸馏数据准入：仅接受可信训练键和独立验证通过的证书。"""
import argparse,hashlib,json,re
from pathlib import Path
from .certificates import balanced
from .graph_certificates import balanced as graph_data
from .hybrid import verify,render_verified
from .preference import parse_answer

def training_registry(per_topic=100,seed=42):
    rows=balanced("train",per_topic,seed)+graph_data("train",per_topic,seed)
    return {r["key"]:r for r in rows}

def admit(records,registry):
    accepted=[];reasons={};seen=set()
    def reject(reason): reasons[reason]=reasons.get(reason,0)+1
    for x in records:
        if not isinstance(x,dict): reject("invalid_record");continue
        key=x.get("key")
        if not isinstance(key,str) or key not in registry: reject("unknown_or_nontrain_key");continue
        row=registry[key]
        if row["partition"]!="train": reject("nontrain");continue
        model=x.get("teacher");rev=x.get("revision");license_id=x.get("license")
        if not isinstance(model,str) or not model.strip() or len(model)>200 or not isinstance(rev,str) or not re.fullmatch(r"[0-9a-f]{40}",rev):
            reject("missing_provenance");continue
        # 这是明确的准入白名单，不替代人工核验上游模型、输出使用权和数据许可。
        if license_id not in ("Apache-2.0","MIT"): reject("license_not_allowlisted");continue
        if x.get("truncated") is not False: reject("truncated_or_unknown");continue
        output=x.get("output")
        if not isinstance(output,str) or len(output)>20000: reject("invalid_output");continue
        cert=parse_answer(output)
        if not verify(row["topic"],row["problem"],cert): reject("invalid_certificate");continue
        if key in seen: reject("duplicate_key");continue
        seen.add(key)
        accepted.append(dict(key=key,topic=row["topic"],question=row["question"],partition="train",
            teacher=model,revision=rev,declared_license=license_id,certificate=cert,
            # 不复制未验证的教师自由文本，重新生成受控数学解释。
            completion=render_verified(row["topic"],row["problem"],cert)+"\n证书："+json.dumps(cert,ensure_ascii=False,sort_keys=True,separators=(",",":")),
            source="teacher_candidate_verified_certificate",raw_output_sha256=hashlib.sha256(output.encode()).hexdigest()))
    return accepted,dict(accepted=len(accepted),rejected=sum(reasons.values()),reasons=reasons,
        scope="certificate verified only; declared provenance requires independent rights review")

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--input",required=True);p.add_argument("--out",required=True)
    p.add_argument("--per-topic",type=int,default=100);p.add_argument("--seed",type=int,default=42)
    a=p.parse_args()
    if not 1<=a.per_topic<=1000: p.error("invalid registry budget")
    registry=training_registry(a.per_topic,a.seed)
    def records():
        with open(a.input,encoding="utf-8") as f:
            for line in f:
                if len(line)>100000: yield None;continue
                try: yield json.loads(line)
                except (ValueError,RecursionError): yield None
    rows,report=admit(records(),registry)
    out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    payload="".join(json.dumps(r,ensure_ascii=False,sort_keys=True)+"\n" for r in rows).encode()
    (out/"train.jsonl").write_bytes(payload)
    report["sha256"]=hashlib.sha256(payload).hexdigest()
    (out/"manifest.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(report,ensure_ascii=False))
if __name__=="__main__": main()
