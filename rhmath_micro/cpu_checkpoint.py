"""CPU AdamW本地训练断点：safetensors+JSON，禁止pickle；同环境重现需独立验证。"""
import hashlib,json,math,random,platform,importlib.metadata
from pathlib import Path

LIMIT=200_000_000
def digest(p):
    if not p.is_file() or p.is_symlink() or not 0<p.stat().st_size<=LIMIT:raise ValueError("invalid checkpoint file")
    h=hashlib.sha256()
    with p.open("rb") as f:
        for block in iter(lambda:f.read(1024*1024),b""):h.update(block)
    return h.hexdigest()

def identity(manifest,fit,dev):
    # 会话时间可以变化，训练计划、完整输入、目标、评测和运行环境不能变化。
    m=json.loads(json.dumps(manifest))
    m["settings"].pop("minutes",None)
    payload=dict(manifest=m,fit=[(r["key"],p,t) for r,p,t in fit],dev=dev,
        versions={n:importlib.metadata.version(n) for n in ("torch","transformers","peft","safetensors")},
        python=platform.python_version(),machine=platform.machine(),system=platform.system())
    return hashlib.sha256(json.dumps(payload,sort_keys=True,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()

def named(model,opt):
    params={n:p for n,p in model.named_parameters() if p.requires_grad}
    if len(opt.param_groups)!=1 or list(map(id,params.values()))!=list(map(id,opt.param_groups[0]["params"])):raise ValueError("optimizer parameter order")
    return params

def group_config(opt):
    return json.loads(json.dumps({k:v for k,v in opt.param_groups[0].items() if k!="params"},sort_keys=True))

def save(stage,model,opt,signature,losses,targets,before):
    import torch
    from safetensors.torch import save_file
    params=named(model,opt);tensors={"torch_rng":torch.get_rng_state().clone()}
    if not losses or not all(math.isfinite(x) for x in losses) or type(targets) is not int or targets<=0:raise ValueError("invalid training cursor")
    spec=[]
    for i,(n,p) in enumerate(params.items()):
        state=opt.state[p]
        if set(state)!={"step","exp_avg","exp_avg_sq"}:raise ValueError("unsupported AdamW state")
        if int(state["step"].item())!=len(losses):raise ValueError("optimizer cursor mismatch")
        spec.append(dict(name=n,shape=list(p.shape),dtype=str(p.dtype)))
        for k in ("step","exp_avg","exp_avg_sq"):
            v=state[k]
            if not torch.isfinite(v).all():raise ValueError("nonfinite optimizer state")
            tensors[f"{i}.{k}"]=v.detach().cpu().contiguous().clone()
    f=stage/"optimizer.safetensors";save_file(tensors,str(f))
    files={k:digest(stage/k) for k in ("optimizer.safetensors","adapter/adapter_model.safetensors","adapter/adapter_config.json")}
    m=dict(schema=1,signature=signature,steps=len(losses),targets=targets,losses=losses,before=before,params=spec,
           optimizer=group_config(opt),python_rng=random.getstate(),files=files)
    (stage/"resume.json").write_text(json.dumps(m,ensure_ascii=False,separators=(",",":")),encoding="utf-8")

def inspect(stage,signature,total,dev_keys):
    stage=Path(stage).resolve();f=stage/"resume.json"
    if not f.is_file() or f.is_symlink() or f.stat().st_size>5_000_000:raise ValueError("checkpoint metadata")
    m=json.loads(f.read_text(encoding="utf-8"))
    if m.get("schema")!=1 or m.get("signature")!=signature:raise ValueError("checkpoint configuration mismatch")
    n=m["steps"]
    if type(n) is not int or not 0<n<total or stage.name!="stage-%04d"%n or len(m["losses"])!=n or not all(math.isfinite(x) for x in m["losses"]):raise ValueError("checkpoint cursor")
    if type(m["targets"]) is not int or m["targets"]<=0 or [r["key"] for r in m["before"]]!=dev_keys:raise ValueError("checkpoint baseline")
    if set(m["files"])!={"optimizer.safetensors","adapter/adapter_model.safetensors","adapter/adapter_config.json"}:raise ValueError("checkpoint file set")
    if (stage/"adapter").is_symlink():raise ValueError("symlink adapter")
    if any(p.is_symlink() or p.suffix in (".bin",".pt",".pth",".pkl") for p in (stage/"adapter").iterdir()):raise ValueError("unsafe adapter file")
    for k,h in m["files"].items():
        if digest(stage/k)!=h:raise ValueError("checkpoint digest mismatch: "+k)
    return stage,m

def restore(stage,m,model,opt):
    import torch
    from safetensors.torch import load_file
    params=named(model,opt)
    expected=[dict(name=n,shape=list(p.shape),dtype=str(p.dtype)) for n,p in params.items()]
    if expected!=m["params"] or group_config(opt)!=m["optimizer"]:raise ValueError("optimizer configuration")
    t=load_file(str(stage/"optimizer.safetensors"),device="cpu")
    keys={"torch_rng"}|{f"{i}.{k}" for i in range(len(params)) for k in ("step","exp_avg","exp_avg_sq")}
    if set(t)!=keys:raise ValueError("optimizer tensor keys")
    for i,p in enumerate(params.values()):
        state={k:t[f"{i}.{k}"] for k in ("step","exp_avg","exp_avg_sq")}
        if state["step"].numel()!=1 or state["step"].dtype!=torch.float32 or state["step"].item()!=m["steps"]:raise ValueError("optimizer step")
        for k in ("exp_avg","exp_avg_sq"):
            if state[k].shape!=p.shape or state[k].dtype!=p.dtype or not torch.isfinite(state[k]).all():raise ValueError("optimizer tensor")
        opt.state[p]=state
    if t["torch_rng"].dtype!=torch.uint8:raise ValueError("rng dtype")
    torch.set_rng_state(t["torch_rng"])
    def tuples(x):return tuple(tuples(v) for v in x) if isinstance(x,list) else x
    random.setstate(tuples(m["python_rng"]))
