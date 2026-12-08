"""加载独立权重并推理，不依赖外部 API。"""
import argparse
import torch
from .model import Config, Micro

def main():
    p=argparse.ArgumentParser()
    p.add_argument("checkpoint")
    p.add_argument("prompt",help="例如 12+34=?A 或 2*x+3=7;x=?A")
    args=p.parse_args()
    state=torch.load(args.checkpoint,map_location="cpu",weights_only=True)
    model=Micro(Config(**state["config"]))
    model.load_state_dict(state["model"])
    model.eval()
    answer=model.answer(args.prompt)
    print(answer if answer is not None else "未生成有效终止答案")
if __name__=="__main__":
    main()
