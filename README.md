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
- [可验证证书 DPO](docs/DPO.zh-CN.md)
- [神经符号混合系统](docs/HYBRID.zh-CN.md)
- [强教师与小底座联合选型](docs/DISTILLATION-STRATEGY.zh-CN.md)
- [教师-学生蒸馏流水线](docs/DISTILLATION-PIPELINE.zh-CN.md)
- [最新 DPO、路由和蒸馏对照实测审计](docs/progress/2026-12-08-A0004-DISTILL.md)

保留 Scratch、Adapt 和 Hybrid，新增 Distill。Qwen3-0.6B 和 MiniCPM5-1B 已完成 CPU LoRA 与 DPO，独立证书生成未改善；混合工具 300/300，受控中文路由 300/300，不代表一般数学推理。三底座对照与真实教师采样已提交，结果待审计，学生训练需通过数据和权利门槛。累计 2600 条程序化课程记录、1200 对合成偏好数据（部分重合）。尚未证明竞赛能力、全域泛化或 Windows 16GB 真机性能。
