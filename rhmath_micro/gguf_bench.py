"""同源GGUF F16/Q4_K_M CPU纯模型配对基准；本机loopback服务，不调用外部数学工具。"""
import argparse,hashlib,json,math,os,socket,statistics,subprocess,time,urllib.request
from pathlib import Path
from .reasoning_repair import score_response,write
from .reasoning_repair_data import splits
from .training_gain import assess_gain

ENGINE_REVISION="7750660a933495cf730681049e9e030855de319b"
BASE="Qwen/Qwen2.5-Math-1.5B-Instruct"
BASE_REVISION="ed26cc9ed72a89baf46a5fa98a1fdba10862ba75"
MAX_NEW=192
CONTEXT=1024

def sha(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for buf in iter(lambda:f.read(1024*1024),b""):h.update(buf)
    return h.hexdigest()

def prompt(q):
    # Qwen2.5 ChatML原始提示；两精度完全一致，不插入参考答案。
    return "<|im_start|>system\nYou are a helpful assistant.<|im_end|>\n<|im_start|>user\n"+q+"\nFirst line: Answer: <exact integer or fraction>. Then give the essential mathematical justification in at most three short sentences. Do not repeat the question.<|im_end|>\n<|im_start|>assistant\nAnswer:"

def parse_result(raw,case,seconds,ttft,max_new=MAX_NEW):
    if raw.get("stop_type") not in ("eos","limit","word","none"):raise ValueError("unknown stop reason")
    timing=raw["timings"];tokens=timing["predicted_n"];ms=timing["predicted_ms"]
    if type(tokens)is not int or not 0<=tokens<=max_new or not math.isfinite(ms) or ms<0 or not math.isfinite(seconds) or seconds<0:raise ValueError("invalid timings")
    complete=raw["stop_type"]=="eos" and not raw.get("truncated",False)
    text="Answer:"+raw["content"]
    return dict(key=case.key,domain=case.level,family=case.family,complete=complete,tokens=tokens,
                seconds=seconds,ttft_seconds=ttft,decode_seconds=ms/1000,
                tokens_per_second=tokens*1000/ms if ms>0 else None,
                prompt_tokens=timing.get("prompt_n"),prompt_ms=timing.get("prompt_ms"),stop_type=raw["stop_type"],
                response=text,**score_response(text,complete,case.answer))

def summary(rows):
    seconds=sum(r["seconds"] for r in rows);correct=sum(r["correct"] for r in rows)
    decode=sum(r["decode_seconds"] for r in rows);ttft=[r["ttft_seconds"] for r in rows if r["ttft_seconds"] is not None]
    times=sorted(r["seconds"] for r in rows)
    return dict(n=len(rows),correct=correct,answer_correct=sum(r["answer_correct"] for r in rows),
        incomplete=sum(not r["complete"] for r in rows),seconds=seconds,
        p50_seconds=statistics.median(times) if times else None,p95_seconds=times[math.ceil(.95*len(times))-1] if times else None,
        median_ttft=statistics.median(ttft) if ttft else None,
        decode_tps=sum(r["tokens"] for r in rows)/decode if decode else None,
        correct_per_minute=60*correct/seconds if seconds else None)

def evaluate_pair(before,after,keys):
    gate=assess_gain(before,after,keys)
    a,b=summary(before),summary(after)
    # 更少的输出不等同硬件吞吐收益；拒绝终答正确性丢失及任一截断退化。
    old={r["key"]:r for r in before};new={r["key"]:r for r in after}
    lost=[k for k in keys if k in old and k in new and old[k]["answer_correct"] and not new[k]["answer_correct"]]
    if lost:
        gate["observed_answer_only_lost"]=lost
        if gate["decision"]!="incomplete":
            gate["decision"]="reject_regression";gate["reasons"].append("answer_only_correctness_lost")
    return dict(gate=gate,answer_only_lost=lost,f16=a,q4=b,promotion="not_approved",
        scope="same llama.cpp engine and source checkpoint; public scalar development, not certified proofs; repeat on target Windows hardware")

def validate_model(path,expected):
    p=Path(path).resolve()
    if not p.is_file() or not 0<p.stat().st_size<=6*1024**3:raise ValueError("model file budget")
    with p.open("rb") as f:
        if f.read(4)!=b"GGUF":raise ValueError("not GGUF")
    h=sha(p)
    if h!=expected:raise ValueError("GGUF digest mismatch")
    return p

class Server:
    def __init__(self,exe,model,folder,threads,deadline):
        self.exe=exe;self.model=model;self.folder=folder;self.threads=threads;self.deadline=deadline;self.peak=0
        self.proc=None;self.log=None
    def guard(self):
        import psutil
        if time.monotonic()>=self.deadline:raise RuntimeError("session time budget")
        if psutil.virtual_memory().available<3*1024**3:raise RuntimeError("low memory")
        if self.proc is not None:
            if self.proc.poll() is not None:raise RuntimeError("llama-server exited")
            rss=psutil.Process(self.proc.pid).memory_info().rss;self.peak=max(self.peak,rss)
            if rss>10*1024**3:raise RuntimeError("server RSS limit")
    def request(self,path,data=None,timeout=3):
        self.guard()
        payload=None if data is None else json.dumps(data).encode()
        req=urllib.request.Request(self.url+path,data=payload,headers={"Content-Type":"application/json"})
        # 禁止环境代理转发本机问题。
        opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
        return opener.open(req,timeout=timeout)
    def __enter__(self):
        import psutil
        if psutil.virtual_memory().available<8*1024**3:raise RuntimeError("preflight needs 8GiB available")
        with socket.socket() as s:s.bind(("127.0.0.1",0));port=s.getsockname()[1]
        self.url=f"http://127.0.0.1:{port}"
        self.log=(self.folder/"server.log").open("wb")
        start=time.monotonic()
        try:
            self.proc=subprocess.Popen([str(self.exe),"-m",str(self.model),"--host","127.0.0.1","--port",str(port),
                "-ngl","0","-t",str(self.threads),"-tb",str(self.threads),"-c",str(CONTEXT),"-np","1"],stdout=self.log,stderr=subprocess.STDOUT)
            while time.monotonic()-start<120:
                self.guard()
                try:
                    with self.request("/health") as r:
                        if json.load(r).get("status")=="ok":
                            self.load_seconds=time.monotonic()-start;return self
                except (OSError,ValueError):pass
                time.sleep(.5)
            raise RuntimeError("server start timeout")
        except BaseException:
            self.__exit__(None,None,None);raise
    def __exit__(self,*args):
        if self.proc is not None and self.proc.poll() is None:
            self.proc.terminate()
            try:self.proc.wait(timeout=5)
            except subprocess.TimeoutExpired:self.proc.kill();self.proc.wait()
        if self.log:self.log.close()
    def generate(self,case,*,rendered=None,max_new=MAX_NEW,max_seconds=45):
        if type(max_new) is not int or not 1<=max_new<=512 or not 0<max_seconds<=60:raise ValueError("generation budget")
        payload=dict(prompt=prompt(case.question) if rendered is None else rendered,n_predict=max_new,temperature=0,seed=42,
                     cache_prompt=False,stream=True,t_max_predict_ms=int(max_seconds*1000))
        t=time.monotonic();ttft=None;parts=[];last=None
        with self.request("/completion",payload,timeout=min(65,max_seconds+10)) as resp:
            for line in resp:
                self.guard()
                if not line.startswith(b"data:"):continue
                data=line[5:].strip()
                if data==b"[DONE]":break
                row=json.loads(data)
                if row.get("error"):raise RuntimeError("server generation error")
                if row.get("content"):
                    if ttft is None:ttft=time.monotonic()-t
                    parts.append(row["content"])
                if row.get("stop"):
                    last=row;break
        if last is None:raise RuntimeError("missing completion final event")
        last["content"]="".join(parts)
        return parse_result(last,case,time.monotonic()-t,ttft,max_new)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--server",required=True,type=Path);p.add_argument("--f16",required=True,type=Path);p.add_argument("--q4",required=True,type=Path)
    p.add_argument("--manifest",required=True,type=Path);p.add_argument("--out",required=True,type=Path)
    p.add_argument("--threads",type=int,choices=(2,4),default=2)
    a=p.parse_args()
    m=json.loads(a.manifest.read_text(encoding="utf-8"))
    if (m.get("base"),m.get("revision"),m.get("engine_revision"))!=(BASE,BASE_REVISION,ENGINE_REVISION):raise ValueError("source identity")
    exe=a.server.resolve()
    if not exe.is_file() or sha(exe)!=m["server_sha256"]:raise ValueError("server identity")
    models={k:validate_model(v,m[k+"_sha256"]) for k,v in (("f16",a.f16),("q4",a.q4))}
    if m["f16_sha256"]==m["q4_sha256"]:raise ValueError("identical model files")
    a.out.mkdir(parents=True,exist_ok=False)
    cases=splits()["transfer"]+splits()["select"][:3]
    keys=[c.key for c in cases]
    if len(set(keys))!=len(keys):raise ValueError("duplicate eval case")
    write(a.out/"manifest.json",dict(**m,threads=a.threads,context=CONTEXT,max_new=MAX_NEW,keys=keys,
        prompt_sha256=[hashlib.sha256(prompt(c.question).encode()).hexdigest() for c in cases]))
    report=dict(status="partial",promotion="not_approved",arms={});write(a.out/"metrics.json",report)
    results={};deadline=time.monotonic()+25*60
    for name,model in models.items():
        folder=a.out/name;folder.mkdir();rows=[]
        with Server(exe,model,folder,a.threads,deadline) as server:
            for case in cases:
                row=server.generate(case);rows.append(row);write(folder/"rows.json",rows)
                print(json.dumps(dict(arm=name,**{k:v for k,v in row.items() if k!="response"})),flush=True)
            report["arms"][name]=dict(**summary(rows),peak_rss_bytes=server.peak,load_seconds=server.load_seconds,model_bytes=model.stat().st_size)
        results[name]=rows;write(a.out/"metrics.json",report)
    report.update(status="evaluated_development",**evaluate_pair(results["f16"],results["q4"],keys))
    write(a.out/"metrics.json",report);print(json.dumps(report),flush=True)

if __name__=="__main__":main()
