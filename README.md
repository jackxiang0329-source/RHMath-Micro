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
- [有界候选搜索](docs/CERTIFICATE-SEARCH.zh-CN.md)
- [图论最优性证明与可验证奖励](docs/VERIFIABLE-REWARD.zh-CN.md)
- [A0002 实测与 A0003 实验](docs/progress/2026-12-08-A0002-A0003.md)
- [图论与奖励数据审计](docs/progress/2026-12-08-GRAPH-REWARD.md)
- [A0003 审计与 A0004 DPO](docs/progress/2026-12-08-A0003-A0004.md)
- [可验证证书 DPO](docs/DPO.zh-CN.md)
- [神经符号混合系统](docs/HYBRID.zh-CN.md)
- [混合系统真实评测](docs/progress/2026-12-08-HYBRID-VERIFIED.md)

Adapt 使用许可允许的开放权重微调，Scratch 保留从零训练研究。Qwen3-0.6B 与 MiniCPM5-1B 已完成真实 CPU LoRA 及候选搜索；A0003 有效证书均 0/4，候选搜索未改善。六类结构化开发题纯工具 300/300，历史搜索失败四题均可回退，但不代表模型本体能力。A0004 DPO 训练待审计。累计 2600 条程序化课程记录、1200 对合成偏好数据（部分问题重合）。尚未证明竞赛能力、全域泛化或 Windows 16GB 真机性能。
