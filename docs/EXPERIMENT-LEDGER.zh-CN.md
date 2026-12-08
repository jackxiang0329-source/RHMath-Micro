# RHMath-Micro 统一实验账本

只追加真实核查结果；开发/迁移非秘密盲测，格式正确、工具正确、形式化通过与自然语言完整证明分别报告。日志所列权重哈希不等于本轮独立重算。历史原文和所有实验链接通过[合并前固定快照](https://github.com/jackxiang0329-source/RHMath-Micro/tree/601bd14b557645ee264d15cd16640974616cf408/docs)保存。

## 1. 当前核心状态（2026-12-08）

| 实验（实际完成） | 训练前→后 | 结论 |
|---|---|---|
| [Scratch-S0001](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/47997503306) | 验证/测试0/64 | 103488参数、30步，链路成立，能力未形成 |
| [Adapt-A0001](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/47998255928) | 格式0/8→1/8 | 人工审计原始及训练后均有两项正确末尾答案；不证明数学增长 |
| Qwen答案/过程监督 | 两组均0/16 | 128条各组，未证实纯模型能力增益 |
| [OpenR1首批](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48029034030) | 2/4→2/4 | 无增益，截断1→1 |
| [OpenR1第二阶段](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48033786843) | 5/8→4/8 | 丢失1、新增0，不采用 |
| [强教师蒸馏](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48033079365) | 教师1/4→1/4；学术2/4→1/4 | 不采用 |
| [数学假设辨析](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48031549431) | 开发0/12→1/12；迁移0/6→1/6 | 正反题对始终0，偏向正条件；不证明掌握假设 |
| [Proof-V2形式证明](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48023950656) | 旧开发4/19→7/19，旧迁移1/11→3/11，新开发1/7→3/7 | 受限专项候选，非一般证明 |
| [Proof-V2 DPO](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48029756292) | 7/19→9/19，3/11→4/11，3/7→2/7 | 新增6、丢失4，不替代V2 |

## 2. 资源与权重实测

| 实验 | 更新 | 监督token | 训练循环秒 | Linux峰值RSS |
|---|---:|---:|---:|---:|
| OpenR1首批 MiniCPM1B | 16 | 20701 | 224.01 | 7442308 KiB |
| OpenR1第二阶段 | 24 | 30317 | 552.07 | 7398872 KiB |
| 强教师 Qwen0.6B | 128 | 33177 | 219.09 | 7180300 KiB |
| 定理假设 Qwen0.6B | 96 | 6297 | 157.63 | 3315928 KiB |
| Proof-V2 | 156 | 原清单见模型记录 | 505.78 | 6506860 KiB |

OpenR1第二阶段扫描4000、候选1226；截断1→1，生成393.74→373.33秒，重载一致。权重 `8ff684327db9a3b857a2ce73de93e352466409101c5f2b0d3d8ff6cdcc6e68fc`。强教师权重 `11788c5863179adec16a487be9034d109f2f18bc1bf61523f514bd296f0611df`。定理假设权重 `fdfc1d61507a527ee772a020158f4df7a1d48a01e92e35dff2deb7fa46e26f32`，开发4正条件正确、0反条件正确，迁移2正、0反，完整字段少量提升可能受格式影响。
固定权重、训练提交、产物摘要及保留期限见 [Proof-V2](../models/proof-v2.json)、[Proof-V2-DPO](../models/proof-v2-dpo.json)、[OpenR1-pilot](../models/openr1-pilot.json)。这些JSON不合并或修改，训练归档有期限，不承诺永久可下载。

[Proof-V2独立重载](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48028516748)：BF16与FP32均13/37通过、37内核状态一致；生成68.03→44.42秒，峰值4.89→2.53GiB。独立托管任务硬件/负载可能不同，非受控同机测速、非Windows端到端，不代表新题泛化。

## 3. 其他历史结果（不同赛道）

- 工具与混合：受控300/300；公开课程样例41/41、超域拒答15/15，39类受控运算。不能当纯模型或通用难题成绩。
- 语义规划：96条LoRA，开发1/12→10/12、负例2/4→0/4；固定权重迁移2/12→7/12，负例2/6→0/6。工具候选不保证原题语义，非纯模型。
- Lean/mathlib：既有4通用引理、30闭合算术命题，Mathlib4.19.0另8一般性命题实际核验；Herald首次46条、92步开发0/19→4/19、迁移0/11→1/11；多步证明94步0/6→0/6。
- UGMathBench早期15变体Qwen0.6B正确2、数学1.5B正确0且全部截断；三底座256token对照均0/8；2K长推理三组均1/2；无64K真实生成证据。不得外推整体准确率。
- 历史训练前后具体题集、失败原因、超时、许可、指标定义和运行日志见固定原文，不能合并不同分母当成统一正确率。

## 4. 最新运行状态

截至本次文档整理查询：[Linux基础CI](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48043690642)和[Windows专项CI](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48043690574)均成功；[保守微调真实实验](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48043690560)已结束失败：收益门槛单元测试通过，但训练入口因 PyTorch 缺少 `float8_e8m0fnu` 属性而退出（依赖兼容性问题），无新增数学训练成绩或可晋级权重。安装日志进一步确认 `sympy==1.13.1` 与 PyTorch 2.9.1+cpu 的依赖冲突，解析器将 CPU 构建替换成了 PyPI 的 PyTorch 2.6.0。Windows真机和Kaggle/Colab GPU均未完成验证。文档整理不重启或取消训练。

[本轮首次保守微调复跑](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48046096528)已通过依赖检查并完成16道题的基线生成。30分钟FP32会话的剩余时间不足以满足后评测预留，0/32次更新，无候选、无权重。CI的成功状态仅表示命令正常退出。后续复跑保持题目、学习率、训练步数和每题生成预算，采用BF16、40分钟软预算，并要求评测完整才算CI成功。

## 5. 历史原始报告索引

合并前版本：[`601bd14b557645ee264d15cd16640974616cf408`](https://github.com/jackxiang0329-source/RHMath-Micro/tree/601bd14b557645ee264d15cd16640974616cf408)。原始实验账本：[Scratch/Adapt详细指标](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/EXPERIMENT-LEDGER.zh-CN.md)；原[README完整阶段记录](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/README.md)。以下30份进度报告按旧文件名索引，内容与来源原样保留于Git历史，不再重复存放于main。

- [A0001-A0002](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/progress/2026-12-08-A0001-A0002.md)
- [A0002-A0003](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/progress/2026-12-08-A0002-A0003.md)
- [A0003-A0004](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/progress/2026-12-08-A0003-A0004.md)
- [A0004-DISTILL](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/progress/2026-12-08-A0004-DISTILL.md)
- [ACADEMIC-TINY](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/progress/2026-12-08-ACADEMIC-TINY.md)
- [ACADEMIC-VERIFIED](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/progress/2026-12-08-ACADEMIC-VERIFIED.md)
- [ASSUMPTION-LONG-PREFERENCE](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/progress/2026-12-08-ASSUMPTION-LONG-PREFERENCE.md)
- [CERTIFICATE-DATA](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/progress/2026-12-08-CERTIFICATE-DATA.md)
- [COMPOSITE-KNOWLEDGE](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/progress/2026-12-08-COMPOSITE-KNOWLEDGE.md)
- [GENERAL-PROOF-PLANNER](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/progress/2026-12-08-GENERAL-PROOF-PLANNER.md)
- [GRAPH-REWARD](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/progress/2026-12-08-GRAPH-REWARD.md)
- [HYBRID-VERIFIED](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/progress/2026-12-08-HYBRID-VERIFIED.md)
- [LEAN-TRANSFER](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/progress/2026-12-08-LEAN-TRANSFER.md)
- [LEAN-VERIFIED](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/progress/2026-12-08-LEAN-VERIFIED.md)
- [LONG-REASONING](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/progress/2026-12-08-LONG-REASONING.md)
- [LONG-TRACE-PROOF-REPLAY](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/progress/2026-12-08-LONG-TRACE-PROOF-REPLAY.md)
- [MATHLIB-PROOF](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/progress/2026-12-08-MATHLIB-PROOF.md)
- [MODEL-REASONING](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/progress/2026-12-08-MODEL-REASONING.md)
- [NEURAL-PROOF-POLICY](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/progress/2026-12-08-NEURAL-PROOF-POLICY.md)
- [OPEN-ACADEMIC](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/progress/2026-12-08-OPEN-ACADEMIC.md)
- [PLANNER-SUCCESS](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/progress/2026-12-08-PLANNER-SUCCESS.md)
- [PLANNER-TRAINING](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/progress/2026-12-08-PLANNER-TRAINING.md)
- [PROCESS-LONG-PROOF-V2](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/progress/2026-12-08-PROCESS-LONG-PROOF-V2.md)
- [PROOF-CONTINUATION](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/progress/2026-12-08-PROOF-CONTINUATION.md)
- [PROOF-PREFERENCE-DEPLOYMENT](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/progress/2026-12-08-PROOF-PREFERENCE-DEPLOYMENT.md)
- [PROOF-SEARCH](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/progress/2026-12-08-PROOF-SEARCH.md)
- [PURE-REASONING-PROOF](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/progress/2026-12-08-PURE-REASONING-PROOF.md)
- [SEARCH-HYBRID](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/progress/2026-12-08-SEARCH-HYBRID.md)
- [TEACHER-PROOF-TRANSFER](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/progress/2026-12-08-TEACHER-PROOF-TRANSFER.md)
- [TINY-POLICY-SPLIT](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/progress/2026-12-08-TINY-POLICY-SPLIT.md)

后续实验直接追加本账本，记录日期、底座版本、数据许可/哈希、步数/token、资源、评分与逐题得失、权重摘要、真实日志、结论及限制。不新增单轮Markdown。
