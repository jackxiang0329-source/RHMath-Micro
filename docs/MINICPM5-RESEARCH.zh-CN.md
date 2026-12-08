# MiniCPM5 系列数学推理借鉴专项（2026-12-08）

## 证据与定位
2026-12-04，面壁智能与 OpenBMB 发布 MiniCPM5-15B-A2.5B。官方模型卡报告 CMO 2026 AI 测试 123/126、官方金牌认定；IMO 2026 为团队自测 32/42，金牌线 29。两项证据性质不同，未在 RHMath-Micro 独立复现。不能据此声称量化版、1B/2B 版或 RHMath-Micro 同样达到金牌水平。
- [官方模型卡与 Apache-2.0 许可](https://huggingface.co/openbmb/MiniCPM5-15B-A2.5B)
- [官方代码和技术说明](https://github.com/OpenBMB/MiniCPM)
- [IMO 评测复现框架](https://github.com/OpenBMB/MiniCPM/tree/main/eval/imo-harness)
- [发布公告](https://www.modelscope.cn/posts/439953)

## 候选模型与分工
| 候选 | 用途 | 状态 |
|---|---|---|
| [MiniCPM5-1B](https://huggingface.co/openbmb/MiniCPM5-1B) | 重点低内存微调候选，与 Qwen3-0.6B 公平比较 | 待实测 |
| [MiniCPM5-2B](https://huggingface.co/openbmb/MiniCPM5-2B) | 扩容候选、推理基线 | 待实测 |
| [MiniCPM5-15B-A2.5B](https://huggingface.co/openbmb/MiniCPM5-15B-A2.5B) | 教师、奥赛证明、架构参考 | 待实测 |
| [官方 GGUF](https://huggingface.co/openbmb/MiniCPM5-15B-A2.5B-GGUF) | 本地低精度推理对照 | 待实测 |
| [Q3_gud-LCO](https://huggingface.co/openbmb/MiniCPM5-15B-A2.5B-Q3_gud-LCO-GGUF) | 16GB 机器优先验证的量化候选 | 待实测 |
| [Q4_K_M-LCO](https://huggingface.co/openbmb/MiniCPM5-15B-A2.5B-Q4_K_M-LCO-GGUF) | 内存允许时对照精度 | 待实测 |

15B 总参数与 2.5B 激活参数不可混淆。全量 BF16 权重理论约 30GB，4bit 理想约 7.5GB，实际另含量化元数据、缓存、运行开销。量化推理可以尝试，16GB CPU 机器不默认训练 15B。原版与量化版成绩需分别评估。
公开 Base、Midtrain、SFT、最终版权重可用于训练阶段对照，须记录实际 revision、许可、依赖。Apache-2.0 允许合规修改和再分发；数据集单独核验授权，保留许可证和署名。不得假设完整预训练数据及全部 RL 实现已开源。

## 技术借鉴与任务顺序
1. 保留当前 Qwen LoRA 实验作为基线，先完成真实训练与日志核验，不覆盖已有成果。
2. 读取 MiniCPM5-1B/2B 模型卡、配置、tokenizer 与官方依赖，锁定提交 SHA；独立环境验证模型类和 chat template，不强行复用 Qwen3 专有参数。优先 1B CPU LoRA（低秩、短上下文、batch 1），实测内存。
3. 参考 MiniCPM5 的高难度数据筛选、JustRL II 训练稳定性、策略持续改进与验证闭环；先实现轻量可验证监督学习及候选排序，再考虑 RL。JustRL II 完整复现未完成，不把近似奖励训练称为同算法。
4. 研究 15B MoE 路由、专家激活与端侧缓存；借鉴计算效率而非直接复制专家权重。小型密集学生与异构 MoE 教师之间用独立校验的解法蒸馏。
5. 原创数学课程：代数、数论、组合、几何、大学数学；重点增加严谨证明、错误证明反例、证明修订、多解法和边界条件检查。
6. 建立统一评测协议：闭卷与工具增强分开；模型、量化档、上下文、候选数、总生成 token、时间限制、评分标准一致。CMO/IMO 已公开赛题可作为复现集而非未来训练后的盲测。
7. Windows 16GB 真机：从短上下文开始，记录系统峰值 RAM、吞吐量、加载耗时与分页，保留操作系统余量。禁止默认下载巨大权重或触发付费服务；未实测不宣称可流畅运行。
8. 决策门槛：按独立数学正确率、证明质量、中文能力、内存、推理耗时选底座，而非按参数或宣传指标。15B 教师或强模型仅在可用资源和预算下运行。

## 当前状态
本专项仅完成资料核验与研发任务登记；MiniCPM5 权重未下载，未运行或微调。既有 Qwen 实验独立推进。下一轮优先完成实际日志审计、统一底座适配层、MiniCPM5-1B 兼容性测试和小规模训练。
