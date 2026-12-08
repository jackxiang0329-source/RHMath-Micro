# RHMath-Micro

面向 16GB 内存电脑的中文数学专用模型研发。目标是通过真实、隔离评测挑战 DeepSeek V4.1 Flash；尚无超越结论。

- [研发总纲](docs/DEVELOPMENT.zh-CN.md)
- [持续研发规范](AGENTS.md)
- [真实实验账本](docs/EXPERIMENT-LEDGER.zh-CN.md)
- [原始随机初始化实验](docs/EXPERIMENTS.zh-CN.md)
- [开源底座 LoRA 实验](docs/ADAPT.zh-CN.md)
- [MiniCPM5 双奥数金牌模型专项研究](docs/MINICPM5-RESEARCH.zh-CN.md)：新增重点候选 1B/2B 与 15B 教师，按真实评测决策。

双路线：Adapt 使用许可允许的开放权重微调，Scratch 保留从零训练研究。所有实验区分纯模型、纯数学工具和混合系统。当前已有一次 103488 参数 Scratch 训练产物，测试 0/64；不能视为数学能力达标。

所有训练必须明确预算、数据来源、模型版本、真实损失、正确率与资源消耗。
