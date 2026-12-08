"""Windows/Linux本地公开数学小试训管理器；手动启动，协作保存停止，不自动升级权重。"""
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from .resource_preflight import snapshot,assess,GIB

def command(out,stop,mode,download=False,parent=None):
    if mode not in ("light","balanced"):raise ValueError("mode")
    steps,minutes,threads=(32,30,2) if mode=="light" else (64,60,4)
    args=[sys.executable,"-u","-m","rhmath_micro.cloud_train","--device","cpu","--base","qwen",
          "--source","original","--precision","lora","--steps",str(steps),"--minutes",str(minutes),
          "--threads",str(threads),"--context","512","--eval-tokens","256","--dev-per-topic","1",
          "--local-guard","--stop-file",str(stop),"--out",str(out)]
    if download:args.append("--allow-download")
    if parent:
        adapter,manifest=parent
        args.extend(["--parent-adapter",str(adapter),"--parent-manifest",str(manifest)])
    return args

def root_dir():
    return (Path.home()/".rhmath-micro"/"public-runs").resolve()

def start_check(root):
    root.mkdir(parents=True,exist_ok=True)
    if any((p/".git").exists() for p in (root,*root.parents)):
        raise ValueError("训练产物不能位于Git仓库内")
    info=assess(*snapshot(),7,3)
    if not info["allowed"]:raise RuntimeError("可用物理内存不足10GiB（含3GiB安全余量）")
    if shutil.disk_usage(root).free<10*GIB:raise RuntimeError("训练目录磁盘剩余不足10GiB")
    return info

def main():
    import tkinter as tk
    from tkinter import ttk,messagebox,filedialog
    root=root_dir();root.mkdir(parents=True,exist_ok=True)
    win=tk.Tk();win.title("RHMath-Micro 本地数学训练管理器");win.geometry("780x570")
    mode=tk.StringVar(value="light");download=tk.BooleanVar(value=False);parent=tk.StringVar(value="")
    status=tk.StringVar(value="未运行。先检查内存；首次需要明确允许下载固定公开底座。")
    state={"proc":None,"log":None,"stop":None,"out":None,"lock":None,"offset":0}
    frame=ttk.Frame(win,padding=12);frame.pack(fill="both",expand=True)
    ttk.Label(frame,text="RHMath-Micro · 单机16GB CPU训练",font=("Segoe UI",16)).pack(anchor="w")
    ttk.Label(frame,text="轻量：32步 / 30分钟 / 2线程；均衡：64步 / 60分钟 / 4线程（先完成轻量实测）。",wraplength=730).pack(anchor="w")
    modes=ttk.Frame(frame);modes.pack(anchor="w",pady=6)
    ttk.Radiobutton(modes,text="轻量（推荐）",value="light",variable=mode).pack(side="left")
    ttk.Radiobutton(modes,text="均衡（需先确认散热）",value="balanced",variable=mode).pack(side="left")
    ttk.Checkbutton(frame,text="允许首次下载固定公开模型（不使用付费API）",variable=download).pack(anchor="w")
    ttk.Label(frame,text="可选：选择已独立评测合格的阶段 metrics.json；热启动不是精确断点。",wraplength=730).pack(anchor="w",pady=(8,0))
    def choose():
        p=filedialog.askopenfilename(initialdir=root,filetypes=[("阶段指标","metrics.json"),("JSON","*.json")])
        if p:parent.set(p)
    pr=ttk.Frame(frame);pr.pack(fill="x")
    ttk.Entry(pr,textvariable=parent).pack(side="left",fill="x",expand=True)
    ttk.Button(pr,text="选择",command=choose).pack(side="left")
    ttk.Button(pr,text="清除",command=lambda:parent.set("")).pack(side="left")
    ttk.Label(frame,textvariable=status,wraplength=730).pack(anchor="w",pady=6)
    log=tk.Text(frame,height=17,wrap="word");log.pack(fill="both",expand=True)
    def append(s):
        log.insert("end",s);log.see("end")
    def release():
        if state["log"]:state["log"].close();state["log"]=None
        if state["lock"]:
            state["lock"].unlink(missing_ok=True);state["lock"]=None
    def check():
        try:
            info=start_check(root);status.set("预检通过：可用内存 %.2f GiB。温度请在厂商工具手动查看。"%(info["available_bytes"]/GIB))
        except (ValueError,OSError,RuntimeError,KeyError) as exc:status.set(str(exc))
    def launch():
        if state["proc"] is not None:return
        try:
            start_check(root)
            import psutil
            if mode.get()=="balanced" and not messagebox.askyesno("资源确认","已完成轻量实测并确认散热正常？"):return
            pm=None
            if parent.get():
                manifest=Path(parent.get()).expanduser().resolve()
                if not manifest.is_relative_to(root) or not manifest.is_file():raise ValueError("仅选择本地公开训练阶段指标")
                if not messagebox.askyesno("权重继承","已独立评测该权重并确认没有退化？"):return
                from .training_gain import checked_stage
                checked_stage(manifest)
                from .long_reasoning import adapter_info
                adapter,_=adapter_info(manifest.parent/"adapter",manifest,"qwen")
                pm=(adapter,manifest)
            lock=root/"active.lock"
            with lock.open("x",encoding="utf-8") as f:f.write(str(os.getpid()))
            state["lock"]=lock
            tag=str(time.time_ns());out=root/("run-"+tag);stop=root/("stop-"+tag+".flag");lf=root/("run-"+tag+".log")
            state.update(out=out,stop=stop,offset=0,logpath=lf)
            state["log"]=lf.open("wb")
            env=dict(os.environ,PYTHONUTF8="1",PYTHONUNBUFFERED="1",HF_HUB_DISABLE_TELEMETRY="1",TOKENIZERS_PARALLELISM="false",OMP_NUM_THREADS="2" if mode.get()=="light" else "4",MKL_NUM_THREADS="2" if mode.get()=="light" else "4")
            state["proc"]=subprocess.Popen(command(out,stop,mode.get(),download.get(),pm),stdout=state["log"],stderr=subprocess.STDOUT,env=env)
            status.set("训练进程已启动；等待下载/基线评测/真实更新日志。")
            append("\n会话："+tag+"\n")
        except Exception as exc:
            if state["proc"] is None:release()
            status.set("启动失败："+str(exc))
    def stop():
        if state["proc"] is not None:
            state["stop"].touch(exist_ok=True);status.set("已请求协作停止，完成当前安全步骤后保存；请勿强制关机。")
    def poll():
        proc=state["proc"]
        if proc is not None:
            try:
                with state["logpath"].open("rb") as f:
                    f.seek(state["offset"]);raw=f.read(32768);state["offset"]+=len(raw)
                if raw:append(raw.decode("utf-8",errors="replace"))
                rc=proc.poll()
                if rc is not None:
                    # 先读取剩余输出，再释放锁。
                    with state["logpath"].open("rb") as f:
                        f.seek(state["offset"]);append(f.read().decode("utf-8",errors="replace"))
                    release();state["proc"]=None
                    status.set("进程退出码 %s；请查看日志与阶段指标，不自动晋级。"%rc)
                    report=state["out"]/"metrics.json"
                    if report.is_file():
                        data=json.loads(report.read_text(encoding="utf-8"));status.set("退出码 %s；开发门槛：%s；仍需独立复核。"%(rc,data.get("gain_gate",{}).get("decision","unavailable")))
            except OSError as exc:status.set("日志读取异常："+str(exc))
        win.after(1000,poll)
    buttons=ttk.Frame(frame);buttons.pack(fill="x",pady=6)
    for label,fn in [("硬件预检",check),("开始训练",launch),("保存并停止",stop)]:
        ttk.Button(buttons,text=label,command=fn).pack(side="left",padx=4)
    def close():
        if state["proc"] is not None:
            messagebox.showinfo("训练仍运行","请先保存并停止，等待进程退出。");return
        win.destroy()
    win.protocol("WM_DELETE_WINDOW",close);win.after(1000,poll);win.mainloop()

if __name__=="__main__":main()
