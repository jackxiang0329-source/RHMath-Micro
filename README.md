# RHMath-Micro

面向 16GB 内存电脑的中文数学专用模型研发。目标是通过真实、隔离评测挑战 DeepSeek V4.1 Flash；尚无超越结论。

- [研发总纲](docs/DEVELOPMENT.zh-CN.md)
- [持续研发规范](AGENTS.md)
- [真实实验账本](docs/EXPERIMENT-LEDGER.zh-CN.md)
- [原始随机初始化实验](docs/EXPERIMENTS.zh-CN.md)
- [开源底座 LoRA 实验](docs/ADAPT.zh-CN.md)
- [MiniCPM5 专项研究](docs/MINICPM5-RESEARCH.zh-CN.md)
- [统一底座对照实验](docs/COMPARE.zh-CN.md)
- [独立精确工具与课程导出](docs/TOOL-BASELINE.zh-CN.md)
- [数学证明证书与推导监督](docs/CERTIFICATES.zh-CN.md)
- [A0002 真实双底座结果及 A0003 实验](docs/progress/2026-12-08-A0002-A0003.md)

Adapt 使用许可允许的开放权重微调，Scratch 保留从零训练研究。Qwen3-0.6B 与 MiniCPM5-1B 均真实 CPU LoRA 成功，短答案训练数学正确率未提升；现转向证书监督。1200 道基础课程逐题通过独立求解核验。纯模型、纯工具、混合系统分别评估；尚未证明竞赛能力或 16GB Windows 真机适配。
