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

Adapt 使用许可允许的开放权重微调，Scratch 保留从零训练研究。首轮 Qwen CPU LoRA 已成功并重载一致；严格格式开发集 0/8→1/8，不等于数学能力提升。MiniCPM5 对照与八类课程数据验证以实际 CI 为准。纯模型、纯工具、混合系统分别评估。
