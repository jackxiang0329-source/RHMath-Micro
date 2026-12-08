"""固定同源模型转换清单；仅在明确联网授权时下载公开底座。"""
import argparse,json,subprocess,shutil
from pathlib import Path
from .gguf_bench import BASE,BASE_REVISION,ENGINE_REVISION,sha
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--llama",required=True,type=Path);p.add_argument("--out",required=True,type=Path);p.add_argument("--allow-download",action="store_true")
    p.add_argument("--extra-precisions",action="store_true",help="同时直接由F16量化Q5_K_M和Q8_0")
    a=p.parse_args();root=a.llama.resolve();out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
    if shutil.disk_usage(out).free < (12 if a.extra_precisions else 8)*1024**3:raise RuntimeError("conversion disk budget")
    rev=subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()
    if rev!=ENGINE_REVISION:raise ValueError("llama.cpp revision mismatch")
    from huggingface_hub import snapshot_download
    model=Path(snapshot_download(BASE,revision=BASE_REVISION,local_files_only=not a.allow_download,allow_patterns=["*.safetensors","*.json","*.txt","*.model","*.jinja"]))
    import sys
    f16=out/"model-f16.gguf";q4=out/"model-q4.gguf"
    bin=root/"build/bin"
    exe=lambda n:bin/(n+(".exe" if sys.platform=="win32" else ""))
    server=exe("llama-server");quant=exe("llama-quantize")
    subprocess.run([sys.executable,str(root/"convert_hf_to_gguf.py"),str(model),"--outfile",str(f16),"--outtype","f16"],check=True,timeout=480)
    subprocess.run([str(quant),str(f16),str(q4),"Q4_K_M","2"],check=True,timeout=300)
    m=dict(base=BASE,revision=BASE_REVISION,engine_revision=rev,server_sha256=sha(server),f16_sha256=sha(f16),q4_sha256=sha(q4),
        quantizer_sha256=sha(quant),f16_bytes=f16.stat().st_size,q4_bytes=q4.stat().st_size,
        provenance="Q4_K_M produced directly from this F16 conversion; unadapted public base, not RHMath trained weights")
    if a.extra_precisions:
        for tag,kind in (("q5","Q5_K_M"),("q8","Q8_0")):
            dst=out/("model-"+tag+".gguf")
            subprocess.run([str(quant),str(f16),str(dst),kind,"2"],check=True,timeout=300)
            m[tag+"_sha256"]=sha(dst);m[tag+"_bytes"]=dst.stat().st_size
        m["provenance"]="All quantized variants produced directly from same F16; unadapted public base"
    (out/"manifest.json").write_text(json.dumps(m,indent=2),encoding="utf-8");print(json.dumps(m),flush=True)
if __name__=="__main__":main()
