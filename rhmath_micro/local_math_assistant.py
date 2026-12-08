"""本地快路径+固定轻量规划器。模型候选不冒充原题验证结果。"""
import argparse,hashlib,json,time
from pathlib import Path
from .solve import solve_request
from .academic_planner import prompt,candidate
from .compare import BASES

WEIGHT_SHA="a91e23b0e0594576ce48ee03b8d7dbf454481e948b1cdd2a12cc0d1e1d1737a9"

class LocalPlanner:
    def __init__(self,adapter_dir,allow_download=False):
        self.adapter_dir=Path(adapter_dir).expanduser()
        self.allow_download=allow_download
        self.model=None;self.tok=None

    def load(self):
        if self.model is not None:return
        weight=self.adapter_dir/"adapter_model.safetensors"
        if weight.stat().st_size!=4602248 or hashlib.sha256(weight.read_bytes()).hexdigest()!=WEIGHT_SHA:
            raise ValueError("fixed adapter weight hash mismatch")
        # 只接受训练记录对应的配置，避免任意适配器配置导致加载未知模块。
        config=json.loads((self.adapter_dir/"adapter_config.json").read_text(encoding="utf-8"))
        if config.get("peft_type")!="LORA" or config.get("r")!=8 or config.get("lora_alpha")!=16 or set(config.get("target_modules",[]))!={"q_proj","v_proj"} or config.get("base_model_name_or_path")!="Qwen/Qwen3-0.6B" or config.get("auto_mapping") is not None:
            raise ValueError("unexpected adapter configuration")
        import torch
        from transformers import AutoTokenizer,AutoModelForCausalLM
        from peft import PeftModel
        torch.set_num_threads(2)
        name,rev,arch=BASES["qwen"]
        kw=dict(revision=rev,trust_remote_code=False,local_files_only=not self.allow_download)
        tok=AutoTokenizer.from_pretrained(name,**kw)
        base=AutoModelForCausalLM.from_pretrained(name,torch_dtype=torch.float32,low_cpu_mem_usage=True,**kw)
        if base.config.model_type!=arch:raise ValueError("unexpected architecture")
        for k in ("temperature","top_p","top_k"):setattr(base.generation_config,k,None)
        model=PeftModel.from_pretrained(base,self.adapter_dir,is_trainable=False)
        model.eval();self.tok=tok;self.model=model

    def __call__(self,question):
        self.load()
        import torch
        tok=self.tok;model=self.model
        ids=tok(prompt(tok,question),return_tensors="pt",add_special_tokens=False).input_ids
        if ids.shape[1]>576:raise ValueError("prompt exceeds budget")
        with torch.no_grad():
            out=model.generate(ids,attention_mask=torch.ones_like(ids),max_new_tokens=192,do_sample=False,pad_token_id=tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id)
        new=out[0,ids.shape[1]:]
        eos=model.generation_config.eos_token_id;eos=[eos] if isinstance(eos,int) else (eos or [])
        truncated=len(new)==192 and int(new[-1]) not in eos
        return tok.decode(new,skip_special_tokens=True),truncated

def assist(question,planner=None,knowledge_db=None):
    start=time.perf_counter()
    direct=solve_request(dict(question=question),knowledge_db)
    if direct.get("status") in ("verified","verified_tool_fallback"):
        return dict(direct,model_called=False,assistant_elapsed_ms=(time.perf_counter()-start)*1000)
    if planner is None or not isinstance(question,str) or not 1<=len(question)<=1500:
        return dict(direct,model_called=False,assistant_elapsed_ms=(time.perf_counter()-start)*1000)
    try:
        text,truncated=planner(question)
        r=candidate(text,truncated)
    except (ValueError,OSError,RuntimeError,ImportError,TypeError,RecursionError):
        r=dict(status="unverified",reason="local planner unavailable or invalid input")
    # 检索片段只在本地展示，没有传入模型提示；不自动确认模型计划。
    return dict(r,model_called=True,route="local_planner_candidate",semantic_verified=False,
        reference_only=direct.get("reference_only",[]),
        warning="模型候选必须核对原题条件和结构化参数；工具验证不等于原题正确。",
        assistant_elapsed_ms=(time.perf_counter()-start)*1000)

def main():
    p=argparse.ArgumentParser();p.add_argument("question");p.add_argument("--adapter-dir");p.add_argument("--knowledge-db");p.add_argument("--allow-model-download",action="store_true");a=p.parse_args()
    planner=LocalPlanner(a.adapter_dir,a.allow_model_download) if a.adapter_dir else None
    print(json.dumps(assist(a.question,planner,a.knowledge_db),ensure_ascii=False,indent=2))
if __name__=="__main__":main()
