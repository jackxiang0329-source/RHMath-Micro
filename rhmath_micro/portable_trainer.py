"""便携数学训练管理器：固定公开课程分段训练，显式下载，保存同计划断点。"""
import argparse,json,os,shutil,subprocess,sys,time,tempfile
from pathlib import Path
from .resource_preflight import GIB,snapshot,assess,portable_budget

PLAN_STEPS=256
SESSION_STEPS=16
SUBJECTS=("Abstract_algebra","Calculus_-_multivariable","Complex_analysis","Differential_equations","Linear_algebra","Probability")
EXCLUSION_REV="1c727eb25bc700cd1395db88ef0684fb801b54aa"

def read(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))

def default_root():
    return Path(__file__).resolve().parents[1].parent/"RHMath-Micro-data"

def storage(path):
    root=Path(path).expanduser().resolve()
    if any((p/".git").exists() for p in (root,*root.parents)):raise ValueError("数据目录不能位于Git仓库内，请选择单独目录")
    root.mkdir(parents=True,exist_ok=True)
    for d in ("cache","tmp","runs"):
        (root/d).mkdir(exist_ok=True)
    return root

def child_env(root):
    root=Path(root)
    cache=root/"cache";tmp=root/"tmp"
    return dict(os.environ,PYTHONUTF8="1",PYTHONUNBUFFERED="1",HF_HUB_DISABLE_TELEMETRY="1",
        HF_HUB_DISABLE_XET="1",TOKENIZERS_PARALLELISM="false",OMP_NUM_THREADS="2",MKL_NUM_THREADS="2",ARROW_NUM_THREADS="1",
        HF_HOME=str(cache/"huggingface"),HF_HUB_CACHE=str(cache/"huggingface"/"hub"),
        HF_DATASETS_CACHE=str(cache/"huggingface"/"datasets"),TORCH_HOME=str(cache/"torch"),
        XDG_CACHE_HOME=str(cache),TEMP=str(tmp),TMP=str(tmp),TMPDIR=str(tmp))

def preflight(root,kind="train"):
    planned,reserve=portable_budget(kind)
    info=assess(*snapshot(),planned,reserve)
    if not info["allowed"]:raise RuntimeError(f"当前可用内存 {info['available_bytes']/GIB:.2f} GiB；{'训练' if kind=='train' else '数据处理'}需 {planned+reserve} GiB（含{reserve} GiB安全余量）")
    if shutil.disk_usage(root).free<20*GIB:raise RuntimeError("训练存储盘至少需要20GiB空余（初始保守预算）")
    return info

def corpus_dir(root):
    return Path(root)/"public-corpus"

def prepare(root):
    from huggingface_hub import hf_hub_download
    from .public_corpus import build
    root=storage(root);dest=corpus_dir(root)
    if dest.exists():raise ValueError("已有语料，不覆盖；请检查语料状态")
    if shutil.disk_usage(root).free<20*GIB:raise RuntimeError("磁盘空间不足")
    work=Path(tempfile.mkdtemp(prefix="prepare-",dir=root/"tmp"))
    excluded=work/"exclude";excluded.mkdir()
    for name in SUBJECTS:
        print("下载固定评测排除数据："+name,flush=True)
        f=hf_hub_download(repo_id="UGMathBench/ugmathbench",repo_type="dataset",revision=EXCLUSION_REV,filename="data/"+name+".json")
        if Path(f).stat().st_size>3_000_000:raise ValueError("排除文件大小超限")
        shutil.copyfile(f,excluded/(name+".json"))
    print("读取固定OpenMath分片，筛选最多2000条公开训练记录。",flush=True)
    report=build(work/"corpus",excluded,2000,20000,0)
    if report["records"]<PLAN_STEPS:raise RuntimeError("有效语料不足，未发布语料目录")
    (work/"corpus").rename(dest)
    print(json.dumps(dict(status="corpus_ready",records=report["records"],sha256=report["sha256"]),ensure_ascii=False),flush=True)

def plan(root):
    corpus=corpus_dir(root);m=read(corpus/"manifest.json")
    if m.get("plan_steps",PLAN_STEPS) not in (256,1024):raise ValueError("训练窗口计划")
    # 校验完整语料SHA；训练进程再核验一次，防止更换文件导致恢复错误。
    return dict(schema=1,corpus_sha256=m["sha256"],steps=m.get("plan_steps",PLAN_STEPS),base="math",dtype="bfloat16",context=1024,threads=2,offset=0)

def newest_stage(root,p):
    """只选同计划完整阶段；不因发现坏断点而静默退回原始底座。"""
    from .cpu_checkpoint import inspect,digest
    candidates=[]
    runs=Path(root)/"runs"
    for stage in runs.glob("run-*/stage-*"):
        if not stage.is_dir():continue
        if stage.is_symlink():raise ValueError("不支持符号链接阶段")
        meta=read(stage/"resume.json");manifest=read(stage.parent/"manifest.json")
        source=manifest.get("source",{})
        if source.get("corpus",{}).get("sha256")!=p["corpus_sha256"] or source.get("offset")!=p["offset"] or source.get("train_only") is not True or manifest.get("settings",{}).get("steps")!=p["steps"] or manifest.get("settings",{}).get("context")!=p["context"] or manifest.get("threads")!=p["threads"] or manifest.get("dtype")!="torch."+p["dtype"] or manifest.get("base")!="Qwen/Qwen2.5-Math-1.5B-Instruct":
            raise ValueError("训练计划不一致，请选择原数据目录或新目录")
        n=meta["steps"]
        if type(n) is not int or not 0<n<=p["steps"]:raise ValueError("异常训练游标")
        candidates.append((n,stage,meta,manifest))
    if not candidates:return None,0,0
    n=max(x[0] for x in candidates);tops=[x for x in candidates if x[0]==n]
    if len({x[2]["files"]["adapter/adapter_model.safetensors"] for x in tops})!=1:raise ValueError("发现同一步数的不同权重，请人工核对")
    _,stage,m,manifest=sorted(tops,key=lambda x:str(x[1]))[-1]
    # inspect要求未完成计划，最终阶段用total+1做完整性检查但禁止再恢复。
    inspect(stage,manifest["checkpoint_signature"],p["steps"]+(n==p["steps"]),[])
    return stage,n,m["targets"]

def train_command(root,out,stop,p,stage=None,download=False):
    args=[sys.executable,"-u","-m","rhmath_micro.cloud_train","--source","public","--corpus",str(corpus_dir(root)),
          "--corpus-sha256",p["corpus_sha256"],"--public-offset",str(p["offset"]),"--base",p["base"],
          "--device","cpu","--cpu-dtype",p["dtype"],"--precision","lora","--local-guard","--checkpoint-state",
          "--public-train-only","--steps",str(p["steps"]),"--session-steps",str(SESSION_STEPS),
          "--context",str(p["context"]),"--threads",str(p["threads"]),"--minutes","30","--stop-file",str(stop),"--out",str(out)]
    if stage:args.extend(["--resume-stage",str(stage)])
    if download:args.append("--allow-download")
    return args

def main():
    p=argparse.ArgumentParser();p.add_argument("--prepare",type=Path);a=p.parse_args()
    if a.prepare:
        prepare(a.prepare);return
    import tkinter as tk
    from tkinter import ttk,filedialog,messagebox
    win=tk.Tk();win.title("RHMath-Micro | 便携数学训练工作站 V2.2")
    sw,sh=win.winfo_screenwidth(),win.winfo_screenheight()
    win.geometry(f"{min(980,max(320,sw-40))}x{min(620,max(240,sh-100))}")
    win.minsize(min(520,max(320,sw-40)),min(320,max(240,sh-100)))
    root_var=tk.StringVar(value=str(default_root()));download=tk.BooleanVar(value=False)
    status=tk.StringVar(value="请选择存储目录。首次需联网准备公开语料和下载数学底座。")
    progress=tk.StringVar(value="已保存训练：未检查")
    data_status=tk.StringVar(value="数据中心：未扫描")
    teacher=tk.BooleanVar(value=False);private=tk.BooleanVar(value=False)
    state=dict(proc=None,lock=None,log=None,offset=0,stop=None,kind=None,root=None,logpath=None)
    frame=ttk.Frame(win,padding=10);frame.pack(fill="both",expand=True)
    # 主操作栏先于所有日志和长说明分配空间，避免DPI缩放挤出按钮。
    buttons=ttk.Frame(frame);buttons.pack(side="top",fill="x",pady=(0,6))
    for column in range(3):buttons.columnconfigure(column,weight=1,uniform="actions")
    ttk.Label(frame,text="RHMath-Micro",font=("Segoe UI",18,"bold")).pack(anchor="w")
    ttk.Label(frame,text="数学模型累计训练 · CPU 2线程 · 每次最多16步 / 30分钟软时限").pack(anchor="w",pady=(0,12))
    ttk.Label(frame,text="存储目录（可以是移动固态硬盘；模型缓存、语料、权重、日志均在此目录）").pack(anchor="w")
    rootrow=ttk.Frame(frame);rootrow.pack(fill="x",pady=(4,8))
    entry=ttk.Entry(rootrow,textvariable=root_var);entry.pack(side="left",fill="x",expand=True)
    def choose():
        if state["proc"] is None:
            path=filedialog.askdirectory()
            if path:root_var.set(path);refresh()
    browse=ttk.Button(rootrow,text="选择目录",command=choose);browse.pack(side="left",padx=6)
    ttk.Checkbutton(frame,text="允许首次联网下载公开数据与固定Qwen2.5-Math-1.5B模型（无付费API）",variable=download).pack(anchor="w")
    ttk.Label(frame,text="数学数据中心 · 目标：全部公开训练分片",font=("Segoe UI",12,"bold")).pack(anchor="w",pady=(10,0))
    ttk.Label(frame,text="OpenMathInstruct-2 / OpenR1-Math-220k / NuminaMath-CoT / MetaMathQA / MathInstruct / 本地审核仓库",wraplength=900).pack(anchor="w")
    ttk.Label(frame,textvariable=data_status,wraplength=900).pack(anchor="w")
    ttk.Checkbutton(frame,text="允许教师自带终答的候选进入冻结窗口（未独立验证）",variable=teacher).pack(anchor="w")
    ttk.Checkbutton(frame,text="允许已人工审核的私有题解进入冻结窗口（权重不得公开上传）",variable=private).pack(anchor="w")
    ttk.Label(frame,textvariable=progress,font=("Segoe UI",12,"bold")).pack(anchor="w",pady=(8,2))
    bar=ttk.Progressbar(frame,maximum=PLAN_STEPS,mode="determinate");bar.pack(fill="x")
    ttk.Label(frame,textvariable=status,wraplength=820).pack(anchor="w",pady=10)
    logframe=ttk.Frame(frame)
    log=tk.Text(logframe,wrap="word",height=3,width=30);scroll=ttk.Scrollbar(logframe,command=log.yview);log.configure(yscrollcommand=scroll.set)
    scroll.pack(side="right",fill="y");log.pack(side="left",fill="both",expand=True)
    def append(s):
        log.insert("end",s);log.see("end")
        if int(log.index("end-1c").split(".")[0])>3000:log.delete("1.0","1001.0")
    def root():
        if not root_var.get().strip():raise ValueError("请选择存储目录")
        return storage(root_var.get())
    def refresh():
        try:
            r=root()
            from .data_center import stats
            ds=stats(r);data_status.set(" | ".join(f"{k}: {v['complete']}/{v['total']}片, 扫描{v['scanned']:,}, 准入{ds.get('accepted',{}).get(k,0):,}" for k,v in ds.get("shards",{}).items())+f" | 私有准入{ds.get('accepted',{}).get('private',0):,}" if ds else "数据中心：未扫描")
            if not corpus_dir(r).is_dir():
                progress.set("公开语料：未准备");bar["value"]=0;return
            p=plan(r);st,n,t=newest_stage(r,p)
            progress.set(f"语料已准备 | 已保存 {n}/{p['steps']} 步 · {t:,} 监督Token（尚未验收）");bar["maximum"]=p["steps"];bar["value"]=n
        except Exception as exc:status.set("进度检查失败："+str(exc))
    def release():
        if state["log"]:state["log"].close();state["log"]=None
        if state["lock"]:
            try:state["lock"].unlink(missing_ok=True)
            except OSError as e:append("\n锁清理失败："+str(e)+"\n")
            state["lock"]=None
        entry.configure(state="normal");browse.configure(state="normal")
    def launch(kind,manifest=None):
        if state["proc"] is not None:return
        try:
            r=root();info=preflight(r,kind)
            tag=str(time.time_ns());out=r/"runs"/("run-"+tag);stop=r/"runs"/("stop-"+tag+".flag")
            if kind in ("scan","freeze","private"):
                if kind=="scan" and not download.get():raise ValueError("扫描公开数据需要允许联网")
                args=[sys.executable,"-u","-m","rhmath_micro.data_center",kind,"--root",str(r),"--stop",str(stop)]
                if kind=="private":
                    if not manifest:raise ValueError("请选择人工审核清单")
                    args.extend(["--manifest",str(manifest)])
                if kind=="freeze":
                    if teacher.get():args.append("--include-teacher")
                    if private.get():args.append("--include-private")
            elif kind=="prepare":
                if not download.get():raise ValueError("首次准备语料需要勾选允许联网下载")
                if corpus_dir(r).exists():raise ValueError("已有语料，无需重复下载")
                args=[sys.executable,"-u","-m","rhmath_micro.portable_trainer","--prepare",str(r)]
            else:
                if not corpus_dir(r).is_dir():raise ValueError("先点击准备公开语料")
                p=plan(r);stage,n,t=newest_stage(r,p)
                if n>=p["steps"]:raise ValueError("本计划已全部完成，需独立评测后制定下一计划；不会自动重置权重")
                args=train_command(r,out,stop,p,stage,download.get())
            lock=r/"active.lock"
            with lock.open("x",encoding="utf-8") as f:f.write(str(os.getpid()))
            state["lock"]=lock
            lf=r/"runs"/(kind+"-"+tag+".log");state["log"]=lf.open("wb")
            state.update(kind=kind,root=r,stop=stop,logpath=lf,offset=0)
            state["proc"]=subprocess.Popen(args,stdout=state["log"],stderr=subprocess.STDOUT,env=child_env(r),cwd=Path(__file__).resolve().parents[1])
            entry.configure(state="disabled");browse.configure(state="disabled")
            status.set("正在执行数据中心任务…" if kind!="train" else "训练已启动；先加载模型，再显示真实更新日志。")
            append("\n会话："+tag+"\n")
        except Exception as exc:
            if state["proc"] is None:release()
            status.set("启动失败："+str(exc))
    def check():
        try:
            r=root();info=preflight(r,"scan")
            train_ok=assess(info["total_bytes"],info["available_bytes"],*portable_budget("train"))["allowed"]
            status.set(f"数据预检通过：可用内存 {info['available_bytes']/GIB:.2f} GiB，训练{'预检通过' if train_ok else '暂未达到9 GiB门槛'}，剩余磁盘 {shutil.disk_usage(r).free/GIB:.1f} GiB。Windows温度请手动查看。");refresh()
        except Exception as exc:status.set(str(exc))
    def stop():
        if state["proc"] is not None:
            if state["kind"] in ("prepare","freeze","private"):
                status.set("当前任务未提供安全暂停，请等待事务完成；不要拔盘。");return
            try:state["stop"].touch(exist_ok=True);status.set("已请求安全停止；当前下载或训练步骤结束、提交断点后退出。")
            except OSError as exc:status.set("无法写入停止标志："+str(exc))
    def poll():
        proc=state["proc"]
        if proc is not None:
            try:
                with state["logpath"].open("rb") as f:
                    f.seek(state["offset"]);raw=f.read(65536);state["offset"]+=len(raw)
                if raw:append(raw.decode("utf-8",errors="replace"))
            except OSError as exc:status.set("存储/日志异常："+str(exc))
            rc=proc.poll()
            if rc is not None:
                release();state["proc"]=None
                status.set("会话完成；训练权重尚未独立验收。" if rc==0 else f"会话退出码 {rc}；请检查日志，保留原有已保存阶段。")
                refresh()
        win.after(1000,poll)
    def import_manifest():
        if state["proc"] is not None:return
        f=filedialog.askopenfilename(filetypes=[("审核JSON清单","*.json")])
        if f and messagebox.askyesno("私有资料","确认清单中的题解均已数学及权利审核？私有数据和权重不应上传。"):launch("private",f)
    for i,(title,fn) in enumerate((("硬件预检",check),("下载 / 续扫全部",lambda:launch("scan")),("保存并停止",stop),("冻结训练窗口",lambda:launch("freeze")),("开始 / 继续训练",lambda:launch("train")),("导入自有仓库清单",import_manifest))):
        ttk.Button(buttons,text=title,command=fn).grid(row=i//3,column=i%3,sticky="ew",padx=2,pady=2)
    ttk.Button(frame,text="快速试训：准备2000条公开语料",command=lambda:launch("prepare")).pack(anchor="w")
    ttk.Label(frame,text="冻结窗口不覆盖旧断点；训练后需独立评测。不要拔盘或休眠。",wraplength=500).pack(anchor="w")
    # 日志最后布局：其高度随窗口缩小，不占据操作栏的空间。
    logframe.pack(side="top",fill="both",expand=True)
    def close():
        if state["proc"] is not None:messagebox.showinfo("会话运行中","请先安全停止训练或等待语料准备结束。");return
        win.destroy()
    win.protocol("WM_DELETE_WINDOW",close);refresh();win.after(1000,poll);win.mainloop()

if __name__=="__main__":main()
