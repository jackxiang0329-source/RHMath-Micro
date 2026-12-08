# 开源底座微调实验

固定 Qwen3-0.6B 的上游 revision c1899de289a04d12100db370d81485cdf75e47ca。CPU FP32 LoRA，rank 8，q_proj/v_proj，batch 1，256 token，训练 8 步。默认是有限预算技术验证，不是有效数学强化承诺。

安装 CPU torch 后安装 requirements-adapt.txt，执行：
```bash
python -m pip install -r requirements.txt --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r requirements-adapt.txt
python -m unittest discover -s tests -v
python -m rhmath_micro.adapt --steps 8 --dev 8 --threads 2
```

首次执行需下载权重和分词器，后续可用 --local-only 离线运行。输出 adapter、metrics.json；仅保存适配器，不复制底座。加载后重新生成核对一致性。训练只用程序原创题，dev 用于开发而非盲测。首轮报告须核查实际日志后填入账本。
GitHub Actions 支持手动触发；仅工作流文件自身变动时触发一次有上限的实验，普通代码提交不重复下载。25 分钟超时，禁止无限运行。16GB 真机适配尚未实测；CPU LoRA 可能较慢，需监控进程内存，遇到不足停止。
