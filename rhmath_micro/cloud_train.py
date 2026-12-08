"""有界公开数学SFT：CPU/CUDA LoRA及单卡QLoRA，纯模型配对评测。"""
import argparse
import hashlib
import json
import math
import random
import shutil
import time
from pathlib import Path

def digest(value):
    return hashlib.sha256(value).hexdigest()

def plan(device, precision, steps, context, minutes):
    if device not in ("auto","cpu","cuda") or precision not in ("lora","qlora"):
        raise ValueError("device/precision")
    if type(steps) is not int or not 8<=steps<=256 or context not in (512,1024,2048) or not 5<=minutes<=60:
        raise ValueError("bounded experiment budget")
    if device=="cpu" and precision=="qlora":
        raise ValueError("QLoRA requires compatible CUDA GPU")
    return dict(device=device,precision=precision,steps=steps,context=context,minutes=minutes)

def paired(before,after):
    a={r["key"]:r for r in before};b={r["key"]:r for r in after}
    if len(a)!=len(before) or len(b)!=len(after) or set(a)!=set(b) or not a:
        raise ValueError("paired evaluation mismatch")
    return dict(total=len(a),before_correct=sum(r["correct"] for r in before),
                after_correct=sum(r["correct"] for r in after),
                gained=sum(not a[k]["correct"] and b[k]["correct"] for k in a),
                lost=sum(a[k]["correct"] and not b[k]["correct"] for k in a),
                before_incomplete=sum(not r["complete"] for r in before),
                after_incomplete=sum(not r["complete"] for r in after),
                before_seconds=sum(r["seconds"] for r in before),after_seconds=sum(r["seconds"] for r in after))

def paired_by_domain(before,after):
    """按真实评测记录中的分学科域分组，而不是原始未展开的课程域。"""
    if not before or {r["domain"] for r in before}!={r["domain"] for r in after}:
        raise ValueError("domain mismatch")
    if len({r["key"] for r in before})!=len(before) or len({r["key"] for r in after})!=len(after):
        raise ValueError("duplicate keys")
    return {d:paired([r for r in before if r["domain"]==d],[r for r in after if r["domain"]==d]) for d in sorted({r["domain"] for r in before})}

def rows_for(source,blocked,steps,dev_per_topic=2,train_seed=42):
    from .reasoning_curriculum import generate
    academic=generate("dev",dev_per_topic,20261208)
    if source=="original":
        rows=generate("train",min(32,max(2,math.ceil(steps/8))),train_seed)
        train=[dict(key=r["key"],question=r["question"],target=r["reasoning"],answer=r["answer"],domain="academic") for r in rows]
        meta=dict(source="original_exact_checked",seed=train_seed)
        dev=[]
    elif source=="openmath":
        if not blocked:raise ValueError("frozen exclusion folder required for teacher corpus")
        from .openmath_distill import SOURCE,REVISION,select,blocked_keys
        from datasets import load_dataset
        from huggingface_hub import HfApi
        from itertools import islice
        info=HfApi().dataset_info(SOURCE,revision=REVISION)
        if info.sha!=REVISION or not info.card_data or info.card_data.license!="cc-by-4.0":
            raise ValueError("teacher revision/license mismatch")
        exclude=blocked_keys(blocked)
        ds=load_dataset(SOURCE,revision=REVISION,split="train_1M",streaming=True)
        it=iter(ds)
        try:data,audit=select(islice(it,60000),exclude)
        finally:
            close=getattr(it,"close",None)
            if close:close()
        if len(data["train"])<96 or len(data["dev"])<8:
            raise ValueError("teacher admission below minimum")
        def conv(r):
            return dict(key=r["key"],question=r["question"],target=r["solution"]+"\nAnswer: "+r["answer"],answer=r["answer"],domain="teacher")
        train=[conv(r) for r in data["train"]]
        dev=[conv(r) for r in data["dev"][:4]]
        meta=dict(source=SOURCE,revision=REVISION,license="CC-BY-4.0",audit=audit,excluded=len(exclude))
        # 保留原有八学科回放，降低单一教师分布偏移；不把回放称为已证明有效。
        replay=generate("train",2,train_seed)
        train=[dict(key=r["key"],question=r["question"],target=r["reasoning"],answer=r["answer"],domain="academic") for r in replay]+train
    else:raise ValueError("source")
    dev+= [dict(key=r["key"],question=r["question"],answer=r["answer"],domain="academic",topic=r["topic"]) for r in academic]
    if {r["key"] for r in train}&{r["key"] for r in dev}:raise ValueError("train/dev overlap")
    return train,dev,meta

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--base",choices=("qwen","minicpm","math"),default="qwen")
    p.add_argument("--source",choices=("original","openmath","public"),default="original")
    p.add_argument("--corpus");p.add_argument("--corpus-sha256");p.add_argument("--public-offset",type=int,default=0)
    p.add_argument("--public-train-only",action="store_true",help="只训练并保存阶段，禁止晋级，独立评测另做")
    p.add_argument("--blocked");p.add_argument("--device",choices=("auto","cpu","cuda"),default="auto")
    p.add_argument("--precision",choices=("lora","qlora"),default="lora")
    p.add_argument("--cpu-dtype",choices=("float32","bfloat16"),default="float32")
    p.add_argument("--steps",type=int,default=32);p.add_argument("--context",type=int,default=1024)
    p.add_argument("--minutes",type=int,default=30);p.add_argument("--eval-tokens",type=int,default=512)
    p.add_argument("--out",required=True);p.add_argument("--allow-download",action="store_true")
    p.add_argument("--parent-adapter");p.add_argument("--parent-manifest")
    p.add_argument("--checkpoint-state",action="store_true");p.add_argument("--resume-stage");p.add_argument("--session-steps",type=int)
    p.add_argument("--local-guard",action="store_true");p.add_argument("--stop-file");p.add_argument("--dev-per-topic",type=int,choices=(1,2),default=2)
    p.add_argument("--threads",type=int,choices=(2,4),default=2)
    p.add_argument("--train-seed",type=int,default=42)
    p.add_argument("--learning-rate",type=float,choices=(1e-5,2e-5,5e-5),default=2e-5)
    a=p.parse_args()
    if a.source=="public":
        if not a.corpus or not a.corpus_sha256 or not 8<=a.steps<=4096 or a.public_offset<0:p.error("public corpus/plan")
        settings=plan(a.device,a.precision,min(a.steps,256),a.context,a.minutes)|{"steps":a.steps}
    else:
        if a.corpus or a.corpus_sha256 or a.public_offset or a.public_train_only:p.error("public arguments require public source")
        settings=plan(a.device,a.precision,a.steps,a.context,a.minutes)
    if not 64<=a.eval_tokens<=1024 or bool(a.parent_adapter)!=bool(a.parent_manifest):p.error("evaluation/parent budget")
    if a.source=="openmath" and not a.allow_download:p.error("teacher source needs explicit download")
    if (a.resume_stage or a.session_steps is not None) and not a.checkpoint_state:p.error("resume/session limit requires checkpoint state")
    if a.checkpoint_state:
        supported=(a.source=="original" and a.base=="qwen" and a.cpu_dtype=="float32") or (a.source=="public" and a.base in ("qwen","math"))
        if a.device!="cpu" or not supported or a.precision!="lora" or not a.local_guard or a.parent_adapter:p.error("checkpoint requires guarded supported CPU LoRA without parent")
    if a.session_steps is not None and not 1<=a.session_steps<=a.steps:p.error("session steps")
    portable_math=(a.device=="cpu" and a.source=="public" and a.base=="math" and a.cpu_dtype=="bfloat16" and a.precision=="lora" and a.local_guard and a.checkpoint_state and a.context==1024 and a.threads==2)
    # 训练进程在导入框架前核对完整预算，避免重复计入已加载的Python/torch。
    if portable_math:
        from .resource_preflight import assess,snapshot,portable_budget,GIB
        memory=assess(*snapshot(),*portable_budget("train"))
        if not memory["allowed"]:raise RuntimeError(f"CPU memory preflight: available {memory['available_bytes']/GIB:.2f} GiB, need 9 GiB")
    import torch
    from transformers import AutoTokenizer,AutoModelForCausalLM,BitsAndBytesConfig
    from peft import LoraConfig,get_peft_model,PeftModel,prepare_model_for_kbit_training
    from .math_backbone_probe import MODELS,eval_score
    from .long_reasoning import adapter_info,CONTEXT
    from .openmath_distill import prompt as teacher_prompt
    from .reasoning_adapt import prompt as academic_prompt
    torch.manual_seed(42);torch.set_num_threads(a.threads)
    if a.checkpoint_state:
        random.seed(42);torch.use_deterministic_algorithms(True)
    device="cuda" if a.device=="auto" and torch.cuda.is_available() else "cpu" if a.device=="auto" else a.device
    if device=="cuda" and not torch.cuda.is_available():raise RuntimeError("no GPU assigned; stop instead of silent CPU fallback")
    if a.precision=="qlora" and device!="cuda":raise RuntimeError("QLoRA requires GPU")
    if a.cpu_dtype!="float32" and device!="cpu":p.error("--cpu-dtype requires CPU")
    if a.local_guard and (device!="cpu" or (a.base!="qwen" and not (a.source=="public" and a.base=="math")) or a.precision!="lora"):
        raise ValueError("guarded local pilot only supports Qwen CPU LoRA")
    if a.stop_file and not a.local_guard:raise ValueError("stop file requires local guard")
    if device=="cpu" and not portable_math:
        from .resource_preflight import assess,snapshot
        if not assess(*snapshot(),7,3)["allowed"]:raise RuntimeError("CPU memory preflight")
    if a.context+a.eval_tokens>CONTEXT[a.base]:raise ValueError("context budget")
    out=Path(a.out).expanduser().resolve()
    if out.exists():raise ValueError("new output directory required")
    out.parent.mkdir(parents=True,exist_ok=True)
    if shutil.disk_usage(out.parent).free<5*1024**3:raise RuntimeError("low output disk")
    out.mkdir()
    started=time.monotonic();deadline=started+a.minutes*60
    def remaining():return deadline-time.monotonic()
    from .local_training_guard import runtime_reason
    def guard():
        if a.local_guard:return runtime_reason(out,a.stop_file)
        return None
    if guard():raise RuntimeError("local resource guard before load")
    name,rev,arch=MODELS[a.base]
    kw=dict(revision=rev,trust_remote_code=False,local_files_only=not a.allow_download)
    if device=="cpu":
        dtype=torch.bfloat16 if a.cpu_dtype=="bfloat16" else torch.float32
    else:
        dtype=torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
    load=dict(torch_dtype=dtype,low_cpu_mem_usage=True,**kw)
    if a.precision=="qlora":
        load.update(quantization_config=BitsAndBytesConfig(load_in_4bit=True,bnb_4bit_quant_type="nf4",bnb_4bit_use_double_quant=True,bnb_4bit_compute_dtype=dtype),device_map={"":0})
    tok=AutoTokenizer.from_pretrained(name,**kw)
    if tok.eos_token_id is None:raise ValueError("missing tokenizer EOS")
    if a.source=="public":
        from .public_corpus import verified_window
        from .reasoning_curriculum import generate
        train,source=verified_window(a.corpus,a.corpus_sha256,a.public_offset)
        source=dict(source="frozen_public_corpus",corpus=source,offset=a.public_offset,train_only=a.public_train_only)
        dev=[] if a.public_train_only else [dict(key=r["key"],question=r["question"],answer=r["answer"],domain="academic",topic=r["topic"]) for r in generate("dev",a.dev_per_topic,20261208)]
    else:train,dev,source=rows_for(a.source,a.blocked,a.steps,a.dev_per_topic,a.train_seed)
    def encode(r):
        fn=teacher_prompt if r["domain"]=="teacher" else academic_prompt
        return tok.encode(fn(tok,r["question"]),add_special_tokens=False)
    fit=[]
    for r in train:
        prefix=encode(r);target=tok.encode(r["target"],add_special_tokens=False)+[tok.eos_token_id]
        if len(prefix)+len(target)<=a.context:
            if a.source=="public" and (set(target[:-1]) & set(tok.all_special_ids)):continue
            fit.append((r,prefix,target))
            if a.source=="public" and len(fit)==a.steps:break
    if a.source=="public":
        source["next_plan_offset"]=fit[-1][0]["position"]+1 if fit else a.public_offset
        source["context_fitting_records"]=len(fit)
        source["selected_source_counts"]={kind:sum(r["origin"]==kind for r,_,_ in fit) for kind in ("openmath","openr1")}
    if a.source=="openmath" and sum(r["domain"]=="teacher" for r,_,_ in fit)<96:raise RuntimeError("too few complete teacher targets fit context")
    if len(fit)<a.steps or any(len(encode(r))+a.eval_tokens>CONTEXT[a.base] for r in dev):raise RuntimeError("insufficient context-fitting data")
    if a.source!="public":random.Random(a.train_seed).shuffle(fit)
    if a.source=="openmath":
        replay=[x for x in fit if x[0]["domain"]=="academic"]
        teacher=[x for x in fit if x[0]["domain"]=="teacher"]
        # 每四条教师轨迹穿插一条回放，不重复采样、不丢失完整目标。
        ordered=[]
        while teacher or replay:
            ordered.extend(teacher[:4]);del teacher[:4]
            if replay:ordered.append(replay.pop(0))
        fit=ordered
    fit=fit[:a.steps]
    # CLI 与图形界面使用同一开发收益门槛，不允许绕过完整阶段检查。
    if a.parent_adapter:
        from .training_gain import checked_stage
        checked_stage(a.parent_manifest,a.parent_adapter)
    parent,pm=adapter_info(a.parent_adapter,a.parent_manifest,a.base) if a.parent_adapter else (None,None)
    manifest=dict(base=name,base_revision=rev,settings=settings,device=device,dtype=str(dtype),source=source,threads=a.threads,dev_per_topic=a.dev_per_topic,
                  train_keys=[r["key"] for r,_,_ in fit],dev_keys=[r["key"] for r in dev],
                  parent_weight_sha256=pm["weight_sha256"] if pm else None,train_seed=a.train_seed,learning_rate=a.learning_rate,eval_tokens=a.eval_tokens,
                  train_target_sha256=digest(json.dumps([t for _,_,t in fit]).encode()),
                  scope="public-only corpus; exact-answer development, not proof certification or blind test")
    resume=None;signature=None;resume_folder=None
    if a.checkpoint_state:
        from . import cpu_checkpoint
        signature=cpu_checkpoint.identity(manifest,fit,dev)
        if a.resume_stage:
            resume_folder,resume=cpu_checkpoint.inspect(a.resume_stage,signature,a.steps,manifest["dev_keys"])
            if sum(len(t) for _,_,t in fit[:resume["steps"]])!=resume["targets"]:raise ValueError("checkpoint target count")
        manifest["checkpoint_signature"]=signature
        manifest["resume_stage_sha256"]=resume["files"]["adapter/adapter_model.safetensors"] if resume else None
    (out/"manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding="utf-8")
    if remaining()<=0 or guard():raise RuntimeError("session budget or guard before model load")
    base=AutoModelForCausalLM.from_pretrained(name,**load)
    if base.config.model_type!=arch:raise ValueError("architecture")
    if guard():raise RuntimeError("local guard after model load")
    if a.precision=="qlora":base=prepare_model_for_kbit_training(base,use_gradient_checkpointing=True,gradient_checkpointing_kwargs={"use_reentrant":False})
    else:base=base.to(device)
    for k in ("temperature","top_p","top_k"):setattr(base.generation_config,k,None)
    load_adapter=resume_folder/"adapter" if resume else parent
    model=PeftModel.from_pretrained(base,load_adapter,is_trainable=True,local_files_only=True) if load_adapter else get_peft_model(base,LoraConfig(task_type="CAUSAL_LM",r=8,lora_alpha=16,lora_dropout=0,target_modules=["q_proj","v_proj"]))
    model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant":False})
    model.enable_input_require_grads()
    params=[v for v in model.parameters() if v.requires_grad]
    opt=torch.optim.AdamW(params,lr=a.learning_rate)
    scaler=torch.amp.GradScaler("cuda",enabled=device=="cuda" and dtype==torch.float16)
    def evaluate():
        model.eval();result=[]
        eos=model.generation_config.eos_token_id;eos={eos} if isinstance(eos,int) else set(eos or [])
        if not eos:raise ValueError("missing model EOS")
        for r in dev:
            if remaining()<=0 or guard():break
            ids=torch.tensor([encode(r)],device=device);t=time.monotonic()
            from transformers import StoppingCriteria,StoppingCriteriaList
            class LocalStop(StoppingCriteria):
                def __call__(self,input_ids,scores,**kwargs):return bool(guard())
            extra={"stopping_criteria":StoppingCriteriaList([LocalStop()])} if a.local_guard else {}
            with torch.no_grad():
                seq=model.generate(ids,attention_mask=torch.ones_like(ids),max_new_tokens=a.eval_tokens,max_time=max(0.1,min(90,remaining())),do_sample=False,use_cache=True,pad_token_id=tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id,**extra)
            generated=seq[0,ids.shape[1]:].tolist()
            complete=bool(generated and generated[-1] in eos)
            raw=tok.decode(generated,skip_special_tokens=True)
            result.append(dict(key=r["key"],domain=r["domain"]+(":"+r["topic"] if "topic" in r else ""),tokens=len(generated),seconds=time.monotonic()-t,complete=complete,correct=eval_score(raw,r["answer"],not complete)["relaxed"],response_sha256=digest(raw.encode())))
        return result
    # 父权重存在时基线是父权重本身，禁止拿原始底座冒充父权重。
    before=resume["before"] if resume else ([] if a.public_train_only else evaluate())
    (out/"before.json").write_text(json.dumps(before,indent=2),encoding="utf-8")
    model.train();losses=list(resume["losses"]) if resume else [];targets=resume["targets"] if resume else 0;latest=None;training_start=time.monotonic()
    initial_steps=len(losses)
    if resume:cpu_checkpoint.restore(resume_folder,resume,model,opt)
    def save_stage():
        stage=out/("stage-%04d"%len(losses));tmp=out/(".stage-%04d.tmp"%len(losses))
        tmp.mkdir();model.save_pretrained(tmp/"adapter",safe_serialization=True)
        record=dict(base=name,base_revision=rev,steps=len(losses),target_tokens=targets,weight_sha256=digest((tmp/"adapter/adapter_model.safetensors").read_bytes()),parent_weight_sha256=manifest["parent_weight_sha256"],status="trained_not_evaluated",scope="adapter warm start only; optimizer/RNG not saved")
        if a.checkpoint_state:
            cpu_checkpoint.save(tmp,model,opt,signature,losses,targets,before)
            record["scope"]="CPU optimizer and RNG continuation; not promoted"
            record["resume_sha256"]=cpu_checkpoint.digest(tmp/"resume.json")
        (tmp/"metrics.json").write_text(json.dumps(record,indent=2),encoding="utf-8");tmp.rename(stage)
        return stage,record
    reason=None
    budget_reason=None
    baseline_seconds=sum(r["seconds"] for r in before)
    reserve=30 if a.public_train_only else max(60, baseline_seconds*1.2)
    available_after_baseline=remaining()
    for r,prefix,target in fit[initial_steps:]:
        reason=guard()
        if reason:break
        if len(before)!=len(dev):
            budget_reason="baseline_incomplete"
            break
        if a.session_steps is not None and len(losses)-initial_steps>=a.session_steps:
            budget_reason="session_step_limit"
            break
        if remaining()<=(30 if a.checkpoint_state and a.session_steps is not None and initial_steps+a.session_steps<a.steps else reserve):
            budget_reason="evaluation_time_reserve"
            break
        ids=torch.tensor([prefix+target],device=device);labels=torch.tensor([[-100]*len(prefix)+target],device=device)
        opt.zero_grad(set_to_none=True);loss=model(input_ids=ids,labels=labels,use_cache=False).loss
        if not torch.isfinite(loss):raise RuntimeError("nonfinite loss")
        scaler.scale(loss).backward();scaler.unscale_(opt);torch.nn.utils.clip_grad_norm_(params,1.0,error_if_nonfinite=True)
        scaler.step(opt);scaler.update();losses.append(float(loss.detach()));targets+=len(target)
        reason=guard()
        if reason and reason!="user_stop":break
        if len(losses)%(32 if a.source=="public" else 8)==0:latest=save_stage()
        print(json.dumps(dict(step=len(losses),target_tokens=targets,loss=losses[-1])),flush=True)
    reason=guard() or reason
    if len(losses)>initial_steps and (latest is None or latest[1]["steps"]!=len(losses)) and reason in (None,"user_stop"):latest=save_stage()
    training_seconds=time.monotonic()-training_start
    model.gradient_checkpointing_disable()
    after=evaluate() if latest and not reason and not a.public_train_only and (not a.checkpoint_state or len(losses)==a.steps) else []
    summary=dict(status="partial",stop_reason=reason or budget_reason or ("time_budget" if remaining()<=0 else None),steps=len(losses),target_tokens=targets,training_seconds=training_seconds,
                 initial_steps=initial_steps,session_updates=len(losses)-initial_steps,
                 saved_steps=latest[1]["steps"] if latest else initial_steps,
                 baseline_seconds=baseline_seconds,evaluation_reserve_seconds=reserve,
                 available_seconds_after_baseline=available_after_baseline,
                 after_seconds=sum(r["seconds"] for r in after),
                 latest_stage=latest[0].name if latest else None,weight_sha256=latest[1]["weight_sha256"] if latest else None,
                 before=before,after=after,peak_cuda_allocated_bytes=torch.cuda.max_memory_allocated() if device=="cuda" else None,
                 promotion="not_approved")
    if device=="cpu":
        try:
            import resource
            summary["peak_rss_kib_linux"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        except ImportError:
            summary["peak_rss_kib_linux"]=None
    from .training_gain import assess_gain
    summary["gain_gate"]=dict(decision="not_evaluated",promotion="not_approved") if a.public_train_only else assess_gain(before,after,manifest["dev_keys"])
    if a.source=="public":
        summary["corpus_sha256"]=a.corpus_sha256
        summary["planned_next_offset"]=source["next_plan_offset"]
        summary["next_offset"]=fit[summary["saved_steps"]-1][0]["position"]+1 if summary["saved_steps"] else a.public_offset
    if a.public_train_only and len(losses)==a.steps and not reason:summary["status"]="completed_training_unevaluated"
    if not a.public_train_only and len(before)==len(after)==len(dev) and len(losses)==a.steps and not reason:
        summary["status"]="completed_development"
        summary["paired"]=paired_by_domain(before,after)
    (out/"metrics.json").write_text(json.dumps(summary,indent=2),encoding="utf-8")
    print(json.dumps({k:v for k,v in summary.items() if k not in ("before","after")},indent=2),flush=True)

if __name__=="__main__":main()
