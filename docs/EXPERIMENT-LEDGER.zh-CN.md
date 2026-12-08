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

[本轮首次保守微调复跑](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48046096528)已通过依赖检查并完成16道题的基线生成，精确终答3/16、未完整生成4/16、总生成845.23秒。30分钟FP32会话的剩余时间不足以满足后评测预留，0/32次更新，无候选、无权重。CI的成功状态仅表示命令正常退出。后续复跑保持题目、学习率、训练步数和每题生成预算，采用BF16、40分钟软预算，并要求评测完整才算CI成功。

[定理条件配对消融](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48046096467)在同一 Linux CPU 作业依次训练打散组与配对组。每组 Qwen3-0.6B BF16、96条轨迹、48次更新、6297个监督 token、学习率 `5e-5`、1024生成 token 上限。两次训练前的逐题生成文本完全相同，训练后均通过适配器重载抽查。打散和配对训练分别耗时 93.31、91.68 秒，峰值 RSS 3323480、3274248 KiB。实验归档包含逐题输出、固定数据哈希和对照 JSON。

| 指标 | 打散组 | 配对组 |
|---|---:|---:|
| 同家族开发严格正确 | 0/12 | 0/12 |
| 未训练家族严格正确 | 1/6 | 0/6 |
| 开发／迁移成对严格正确 | 0/6、0/3 | 0/6、0/3 |
| 开发／迁移截断 | 2、1 | 3、0 |
| 开发／迁移总生成秒数 | 219.81、106.99 | 304.97、34.52 |

放宽结论独占一行及尾部句号，仍要求精确 JSON 字段和完整 EOS，两组开发和迁移均各为1题正确，迁移反例均0/3。逐题复核：打散组弱收敛正例只给结论。配对组答对该正例的判断和数值，但只验证了 `e_1`，没有证明对任意测试向量的内积极限。两组仍把有界对角算子当作紧算子，并误算稀有事件随机变量的期望。配对组迁移输出较短，不能把总耗时降低解释为同质量提速。两组权重均不晋级。实际下载的适配器 SHA256 与日志一致：打散 `eac4cd193cce054b6a2ff43f16ae371ba9cb3695dbcd1e1048f36f4f290ba23e`，配对 `764816937afe4dcd9acf9310352797fe1c939559208aa893a519fd8640b97c9c`。

[BF16保守微调复跑](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48049278342)使用固定 Qwen3-0.6B `c1899de289a04d12100db370d81485cdf75e47ca`、两线程、训练上下文512、学习率 `2e-5`、每题512生成 token。40分钟软预算内完成4/32次更新和296个监督 token；训练循环1223.35秒，Linux峰值RSS为2519952 KiB。保留的后评测时间触发停止，CI如实标为未完成。16道开发题均完成前后对照，精确终答3/16→2/16，新增0、丢失1（微积分）；未完整生成4→3，微积分和线代各新增1处未完整，原有3处未完整转为完整。总生成591.15→575.49秒，伴随准确率退化，拒绝权重晋级。两次运行的FP32与BF16基线耗时分别845.23与591.15秒，托管机器与负载未控制，不能据此推断本机提速。训练循环耗时需按前向、反向与优化器复测定位。

产物 `16163634321` 已复算适配器 SHA256 `c1a7be5f7b6916ceb3f0f53246977b585547cfdac141f8688497132a8973a257`，并核验前后题目身份与清单一致。固定的训练目标序列哈希为 `bccdda39cfccd835f5bc939166440fca5c20bd7ff95d1c1e8f04e8d2a0a2d503`。配对消融产物号为 `16163446018`。两项均为公开开发实验，独立盲测及完整证明正确率仍待验证。

[三底座首次对照](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48062738386)使用9道原创选模题，每题192个生成 token。Qwen3-0.6B、Qwen2.5-Math-1.5B-Instruct、DeepScaleR-1.5B 共27次生成全部在答案前截断。此轮无法按数学能力选模，未训练。归档保留题目与原始输出。

[先答后证同预算复测](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48066966963)固定3个上游模型版本，采用 BF16、两线程、每题192个生成 token 和45秒上限，用独立进程记录各底座的内存。选模集每个层次3题，参数与训练分区隔离，按完整生成且数值正确的题数选模。已完成的首行数值可在后续证明截断时单独计分。

| 底座 | 数值正确 | 完整生成且数值正确 | 未完整生成 | 生成 P50 | Linux 峰值 RSS |
|---|---:|---:|---:|---:|---:|
| Qwen3-0.6B | 0/9 | 0/9 | 0/9 | 7.22 秒 | 2284132 KiB |
| Qwen2.5-Math-1.5B-Instruct | 4/9 | 3/9 | 6/9 | 43.15 秒 | 3933148 KiB |
| DeepScaleR-1.5B-Preview | 1/9 | 0/9 | 9/9 | 42.20 秒 | 12211196 KiB |

该英文短输出试验选择 Qwen2.5-Math-1.5B-Instruct，固定 `ed26cc9ed72a89baf46a5fa98a1fdba10862ba75`（Apache-2.0）。DeepScaleR 固定 `e3f524ce413a296b4d388e7560dd5c82c1c56725`（MIT），本轮峰值超过10 GiB目标。选中的模型在12道训练题上产生了4个可复核数值错误：两个协方差答案漏掉由同一随机变量产生的项，两个尾部期望答案把固定单项随阈值变化的表现用于一致上界。累计时间不足留出完整后测，此轮更新为0步。归档 `16172816154` 供独立纠错作业复用，迁移集有6道不同家族的题，从未用于选模或训练。

[复用选模归档的纠错试验](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48072938927)由同一底座从原始权重开始，用4道真实错题各更新1次。前一步作业 [48072334944](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48072334944) 随并行提交被自动替换，未执行训练。实际完成作业共4步、202个监督 token、训练11.57秒，Linux峰值RSS 5152236 KiB，重新核对归档中的适配器 SHA256 为 `27bdc3705bd028ea057aa7a1836041276decb9d4f4ffc89938ec0c04824b6074`。

旧评分下，6道迁移题的完整生成且数值正确为1/6→2/6，9道选模题为3/9→2/9。逐题复核发现，迁移集表面新增的有理式题首行答3，正文在排除分母为零后推得0，末尾也答0。选模集表面丢失的根式题在训练前同样有两个互相矛盾的答案（首行15，末尾10）。加入首行和末尾数值冲突检测后，按同一输出重算，迁移集1/6→1/6，选模集2/9→2/9。唯一保留的迁移数值正确题仍缺紧算子范数下界证明。此小样本试验未证实完整证明或陌生题正确率增益，权重未晋级。迁移集同一作业总生成时间146.10→138.25秒，未完整生成3→2，尚需重复测量。档案 `16173907619` 保留原始输出。评分协议升级后的正式复跑应新建同版本选模归档。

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

## 6. 主线同步与下一阶段受控纠错（2026-12-08）
并行研发分支 `3a7bbe168672a3ca91ebbe4b96912fc5ff3897e2` 已包含原 main 文档整理提交，核对其日志账本后以非强制快进方式继承，保留全部真实历史。原 PyTorch 降级冲突已在该分支修复（SymPy 1.14、固定CPU构建及pip check）；Windows用户真机仍未执行。最新 [Flash公开教师轨迹到Qwen3.5-0.8B实验](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48078413645) 检查、依赖安装与数据下载完成，训练命令尚在运行；未核实权重/结果，不作为已达标模型，教师版本以数据上游署名为限。无需调用付费API。
新实验：Qwen2.5-Math-1.5B固定底座，BF16 CPU两线程，从同一原始底座分别12次rank8更新，lr2e-5；前6次同样的协方差/尾部期望定向纠错，后6次分别重复目标题或回放不同家族（根式、级数、弱收敛）。训练新参数与历史选模、训练、迁移题全部隔离。16道评测：4道目标家族新参数、9道历史保留题、3道新家族（同余、斜投影、L2收敛）；独立核对精确参考答案及关键推导，仍非秘密盲测、完整证明未独立评分。每6步保存阶段、逐题完整性/得失及速度，比较器要求两组完整12步、同配置和相同基线输出，否则拒绝比较。监督token不同，托管机不同，不声称等算力或速度因果。先试验是否减轻遗忘，再扩大课程；所有候选不自动晋级。

### 0.8B蒸馏实际停止与归档恢复
[原训练48078413645](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48078413645) 已失败退出：1451条原始候选中834通过初筛，613因末尾精确数值不符或无法解析被拒、4因长度；排除题哈希5679。通过初筛不代表证明逐步核验或原题版权已全部确认。基线9题均未在55秒内完成，单题生成75–83 token；后测仅2题，同样截断，30分钟软预算耗尽。日志显示Qwen3.5缺加速库而使用PyTorch回退，不凭此断言瓶颈全部由回退导致。已保存归档 [16178391953](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48078413645/artifacts/16178391953)，ZIP摘要 deff10834399438cf1938f4a9d5106c4a0ecfc9d2b357a8365ca260eeb74e3ea，归档大小690889字节；未直接读取归档内部，更新步数、监督token和适配器摘要以恢复任务核查为准。禁止把834条初筛当实际训练量或成功成绩。
新增恢复入口：冻结归档元数据、逐步更新顺序/目标token/数据及权重哈希，复用同一可信适配器，不重新训练；固定底座、BF16两线程、新的先答后证协议（128输出token、每题50秒），逐题交替基线/适配器顺序，9题配对评测并分离数值正确、完整生成正确、矛盾、截断、耗时。不同提示和预算不可直接与原实验作因果比较，完整终答并非完整证明认证。归档独立读取和评测尚未完成，所有权重不自动晋级。
上一轮main [基础CI](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48084373986)、[Windows专项](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48084373913)、[课程工具](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48084374051)已通过；其他训练任务按实际日志继续验收，不重复启动同一实验。

蒸馏入口补强：显式 --train-only 和20/30/40分钟软预算；每2个有效更新原子发布完整适配器、逐步记录及摘要；资源不足优先保留已保存阶段，不再强行复制或后测；每步输出耗时相关日志供后续吞吐定位。默认联合评测预留每题前后测预算及保存余量，单题软时限不超过剩余预算。未自动重启原蒸馏任务，先完成归档独立评测。阶段保存不是精确优化器断点恢复。

### 多步证明义务监督试验（2026-12-08）
上一轮 [CPU基础CI 48085597897](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48085597897) 已通过；[0.8B恢复48085297879](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48085297879) 已通过专项测试、固定归档摘要验证、下载及训练记录/权重核验，真实配对生成仍在执行，未获得最终收益。新增原创三字段证明义务课程：24条训练、6条同家族新参数开发、6条不同训练家族开发（非历史全局未见，亦非盲测）。6个训练家族覆盖根式筛根、容斥、协方差、最小多项式、尾期望与压缩映射；迁移家族为有理定义域、斜投影、L²收敛。数学参考采用精确整数/分数、有限枚举、矩阵代数以及显式解析推导；自由文本证明仍须独立审阅。每题三个中间量/结论独立计分，同时要求唯一末行JSON、EOS及全字段正确；不将结构化字段当作证明认证。Qwen3-0.6B BF16两线程，24次rank8 LoRA，lr2e-5，768训练上下文、256输出/40秒每题、30分钟软预算；每4步保存完整阶段、逐题前后对照、同家族及不同训练家族分开统计。训练是有界初试，不自动升级，待真实结果。未增添Markdown文件。

### 强教师复验与CPU量化启动
[强教师复验48084374109](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48084374109) 完成128步、33177监督token、训练299.84秒，峰值6725992 KiB，教师开发1/4→1/4，学术2/4→1/4、截断0→1，学术总生成97.20→130.74秒，拒绝晋级；日志权重SHA256 3141fd07397b124d69c246beaff16f8b4b903976a8574fc04237ed67177d107d，重载首题一致，未独立复算。上一轮证明义务提交基础CI [48086614147](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48086614147) 已通过，实际训练仍在运行。保守微调复验48084373973失败，原因待核查，不假定产生有效权重。用户确认数学与速度双P0。新增固定CPU引擎源代码构建、同源F16转换与Q4_K_M、同题流式纯模型配对评测、首片段延迟、生成吞吐、正确题/分钟、内存与逐题退化门槛。实际量化与Windows性能尚未核验；短推理蒸馏具体训练待实施，未将已有长轨迹直接删节作为正确短证明。

短推理蒸馏首轮实施：同一Qwen2.5-Math-1.5B底座、BF16 CPU两线程、12次更新、lr2e-5；6类数学题各2个新参数，人工改写紧凑但保留必要推导的参考证明，与原较详细参考进行同题同更新次数消融，6道同家族新参数及3道不同家族开发配对评测。实际token数量必须缩短才运行；两个组监督token不同，托管机器不同，不声称等算力或因果提速。每4步保存阶段，记录数值、截断、前后得失、生成耗时及峰值RSS；待独立证明审阅，不自动晋级。并修复保守微调复验48084373973的 `paired evaluation mismatch`：按真实展开的学科域分组，非原始academic域，防止空分组致最终报告未写出；原归档仍需独立审计，不重跑或捏造旧结果。
[定理条件复验48084374261](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48084374261) 96步6297监督token、156.23秒、峰值3444836 KiB；开发0/12→1/12、迁移0/6→1/6，完整正反对均为0，负条件正确均0。权重日志摘要与先前相同 fdfc1d61507a527ee772a020158f4df7a1d48a01e92e35dff2deb7fa46e26f32，重载一致；开发生成261.66→73.93秒、迁移301.03→37.08秒，输出大幅缩短但未证实完整数学能力，拒绝晋级。

### 0.8B归档恢复完整结果（2026-12-08）
[48085297879](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48085297879) 已完成归档审计和9道真实配对生成，CI成功。实际原蒸馏仅1/64步、358监督token、1198.68秒（约0.299监督token/s，含阶段保存，不代表纯反向吞吐），适配器SHA256独立核对 `c8042eee1b22fa294572d1c52dc6309d41b6819289f0a04a819af2475df131a3`。新先答后证协议下，数值正确2/9→2/9、完整且数值正确0/9→0/9、截断8→8、生成610→612 token、总耗时427.50→429.45秒、中位50.21→50.49秒，Linux峰值2259824 KiB。`no_demonstrated_gain`，不晋级、不自动继承或复跑原64步慢速配置。准确率、效率均须改善后才重新考虑此候选；小样本非盲测，不外推全学科。GGUF专项 [48088034371](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48088034371) 单测已过，正在构建固定CPU引擎；[短证明对照48088413846](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48088413846) 已排队。本轮新增实验尚无实际量化或短证明收益。

### 分级推理与短证明归档审计（2026-12-08）
[定向错题重训组48084374040/job147540744642](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48084374040/job/147540744642) 实际完成12步、648监督token、14.08秒训练，Linux峰值5254888 KiB；16题完整数值正确4→4，截断10→10，总生成400.06→404.07秒；目标4题0→0、保留9题3→3、新家族3题1→1，均无已证实增益。日志权重03747963104cde38ad9334708857116c25d7d15a38ec80fe9ee6d4f990b37cbb，未独立重算。回放组仍运行，不能先下对照结论。[GGUF48088034371](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48088034371) 专项单测已通过、引擎仍构建；[短证明48088413846](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48088413846) 完整证明组专项单测通过、训练命令运行；[多步义务48086613850](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48086613850) 数据审计通过、训练命令运行。上一轮CPU/Windows测试48088413750、48088413747均通过。新增分级推理策略与完整消耗核算、快速错误接受指标、部分量化评测退化门槛修复，以及短证明双组归档复算入口；待既有训练/转换结束后复用其产物，未再次启动模型训练或构建。当前新策略仅源码及测试，实际速度收益未证实。并行MiniCPM Flash教师复验分支存在，未合入主线，须先核对是否与当前阶段保护冲突、验证实际收益。

### 首次GGUF真实CPU结果及下一轮四精度对照（2026-12-08）
[48088034371](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48088034371) 已完整成功：Qwen2.5-Math-1.5B原始底座同引擎同机2线程，9道公开题，F16→Q4_K_M生成吞吐10.9888→32.8508 token/s（2.99倍），P50 18.217→6.437秒，首输出片段中位1.033→0.744秒，总耗时143.416→45.971秒，文件3093668896→986048032字节，RSS3272732672→1772826624字节；完整且数值正确1→2，数值正确4→3，截断6→4，丢失radical-7且新增2题完整正确，严格门槛reject_regression，禁止晋级。F16 SHA256 10547631d1664886cbf52f40345577435ab602b2da04131551c430c5f162bfb8，Q4 19df2c8f426ed35fd86261478782201632c4f80a7d593df7ff9df729cd9c8ba9，日志报告；非用户Windows真机或已训练权重、非独立完整证明评测。
[多步证明义务48086613850](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48086613850) 完成24步、2055监督token、25.10秒训练、峰值3179768 KiB；12题全字段完整正确0→0，三字段各0→0，截断10→9但tail新增截断，拒绝晋级；总生成444.39→423.16秒。日志权重8397df23a4225769b714bc945797c6bb537921b3fd4b0007cc62aa751d86589a。训练格式未掌握，不能把结束率改善当数学理解。
本轮新增同源F16/Q4_K_M/Q5_K_M/Q8_0四精度18题开发评测，保留旧9题并加入9条原创精确答案和参考论证，中学/大学/研究生各6题；不训练这些开发题。逐题拒绝原正确题丢失、原完整变截断，分别报告数值、EOS、速度及RSS。仅合格开发候选可排序，仍不自动晋级。复用同一任务内Q4文件执行分级推理诊断（Q4先前已拒绝，非部署）；旧归档未包含模型和引擎，所以必须重新转换和构建一次，不重复开启独立构建任务。新精度及分级收益尚待实测。上轮基础CI48089542767通过。

### 数学逻辑错误偏好训练（2026-12-08）
[完整证明组48088413846/job147555097509](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48088413846/job/147555097509) 实际12步、670监督token、194.02秒训练、RSS峰值5806940 KiB；9题完整数值正确1→1、终答正确1→1、截断5→3，生成322.42→270.22秒（约16.2%下降）、1273→1028 token；speed_candidate，尚非数学增益，需同机重复测速与独立证明复核。原始完整与简洁计划token 670/630，简洁组仍执行；不提前比较。日志权重 e5c206f5b659d2450a58d93e8b8978a0f9aaf27b7137d777d54e6638b0493881，未独立重算。四精度48091019589仍构建，上一轮基础CI48091019756通过；回放组仍运行。
新增数学逻辑偏好课程24个训练对（12个错答案、12个同答案错误证明）、12个不同参数偏好开发对、12道自由生成开发题（6个新参数和6个旧迁移保留题）；根式定义域、容斥、裂项、协方差、弱收敛与尾期望六家族，数学负例有显式错误陈述，不声称为模型生成实错。Qwen2.5-Math-1.5B BF16 CPU两线程，固定参考logprob，rank8 LoRA，24次DPO更新，beta=0.1、lr=1e-5，正确轨迹平均NLL锚系数0.1，顺序反向传播减少内存、每4步保存阶段。长度不同可能影响序列偏好分数，分别记录chosen/rejected token、绝对及相对margin、正确轨迹logprob变化与无候选自主解题，偏好提高不是证明正确率提高。自由生成逐题正确、终答、截断、耗时门槛；拒绝任何原正确题丢失，不自动晋级。课程和入口已提交，待真实训练结果；不重复四精度构建或既有长短训练。

### 真实知识回放结果及CPU断点试验（2026-12-08）
[回放组48084374040/job147540745512](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48084374040/job/147540745512) 完成12步、672监督token、204.06秒训练、RSS峰值5011704 KiB；16题完整正确4→4、截断9→10、总生成613.09→624.05秒；目标0/4→0/4，保留3/9→3/9，新家族1/3→1/3，新增大学截断，拒绝晋级。权重日志摘要8634e1ed2645037415990624c99c63c8ee91b8c35546419e7361dbfd9546d8d6。两组各自报告有效，但[比较任务](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48084374040/job/147569550784) 返回 baseline_or_config_mismatch，不能归因回放的相对优劣；独立托管机及软时间截断可能导致不同基线。后续对照优先同机、固定token，保留全部基线输出。四精度48091019589仍转换，短证明简洁组48088413846仍训练，逻辑偏好48092172728正在实际训练；上轮基础CI48092172538通过。
新增受控CPU Qwen FP32 原创课程断点入口：显式 --checkpoint-state，每8步及安全停止保存LoRA、AdamW一二阶矩与step、PyTorch CPU RNG、Python RNG、已完成loss与监督token、原始基线、完整输入/目标及版本配置摘要。仅safetensors+JSON，无pickle，拒绝不同配置、数据、版本、摘要、游标；恢复到新目录，不更改父阶段；中间阶段仍非晋级候选。增加小模型确定性连续与恢复对照单测、真实8步分4+4的有界数学训练任务，原始基线仅做一次。实际完整训练复验待完成；同版本CPU环境才有复现前提，不能声称跨机器位级一致；暂不支持GPU、QLoRA、GUI自动恢复或私有训练。已保存步数与本次内存中更新分别记录，软资源检查不保证硬峰值。无新增Markdown。


### 最终目标分层与数学分析、线性代数条件辨析（2026-12-08）
用户确认的九类目标已合并到研发总纲第1.1节（提交 `2d5936d8bc75d731fe24571df63b15b6240cf20a`），不增设独立Markdown。模型本体与本地推理速度仍为双P0。核对上一轮CPU基础CI 48093117493、Windows 48093117516 已通过；CPU断点续训 [48093117498](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48093117498) 专项测试通过、第一段真实训练进行中，数学逻辑偏好 [48092172728](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48092172728) 仍运行，未核实新的训练收益，不重启原实验。
新增 `proof_condition_data.py` 及专项测试，覆盖平方零矩阵秩上界及可达性、乘积秩下界及构造、一致收敛与求导交换条件、强收敛与算子范数收敛区别。16条原创偏好训练对（8条错终答、8条同终答错误论证）、8条新参数偏好开发对、10道自由生成开发题（4道新参数与6道历史迁移保留题）。复用原DPO+正确轨迹NLL锚、固定Qwen2.5-Math-1.5B、BF16 CPU两线程、rank8、lr1e-5、beta0.1、30分钟软会话，计划16更新；新增课程标识与分区审计，不把人工负例称作真实模型错误，不把数值正确或偏好分数等同完整证明。专项工作流提交 `335cb494e62eeb335ca3b590b40e361056a27f9a`，测试、训练步数、权重、收益尚待真实运行核验。任何候选仍不自动晋级，不替换既有权重。未使用付费API、私有资料或外部教师代答。

### 成对数学条件变化训练（2026-12-08）
[CPU基础CI48093117493](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48093117493) 与 [Windows专项48093117516](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48093117516) 已通过。[真实CPU断点48093117498](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48093117498) 专项测试及依赖检查完成，首4步实际数学任务仍执行；四精度48091019589进入实际数学推理，逻辑偏好48092172728和简洁证明48088413846仍执行。并行新增的证明条件课程保留，未覆盖其成果。
新增互补反事实课程：6家族（线性同余可解性、开区间绝对值解、相关方差、矩阵零空间、L²临界指数、循环群同态），每对仅改变关键条件且精确答案不同。24对训练48条证明轨迹、6对新参数开发12题、3道历史迁移保留题；枚举、精确分数、矩阵秩和解析证明核对。Qwen2.5-Math-1.5B BF16两线程，24次rank8 LoRA，lr2e-5，两条轨迹各半损失顺序回传共同更新，每4步保存，40分钟软预算。双方同时正确、同答案错误、单侧正确、原有知识与总生成耗时独立记录；原正确终答丢失或新截断拒绝。公开开发题非秘密盲测，精确终答非完整证明认证，尚无数学增益证据，不自动晋级，不声称相对于不同历史训练配置的因果收益。文档保持6份。

### 逻辑偏好训练预算失败与修复（2026-12-08）
[48092172728](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48092172728) 已失败：24个训练偏好对和12个开发偏好对完成冻结参考分数计算，12题基线生成完成（完整数值正确2/12）；参考预计算约8分钟，基线约6分钟，旧预算公式将全量参考成本重复纳入后测预留，实际0次更新，RuntimeError: no updates。原归档16183397446仅为数据/基线/参考审计记录，不含可晋级权重。修复为禁用LoRA适配器的冻结原底座按训练对实时算参考分数，后测仅预留开发参考成本；新增分离模式20分钟训练、30分钟独立重载评测，保存每4步阶段及实际参考记录，后测重新计算同一底座基线、偏好和自由生成评分，校验数据、配置、顺序、token、权重摘要及适配器身份。部分更新可作为诊断，但不视为完成计划；不自动晋级。实际新训练及独立后测尚未完成；其他四精度、短证明及断点任务继续，未重复开启。

### 公开数学大语料主线（2026-12-08）
用户确认最大有效数学能力增益、直接复用数十万公开数学题解。新增流式固定版本语料构建、全局精确去重、冻结排除、确定性分区、SHA256及顺序游标；OpenMath原始/增强题终答一致性初筛，OpenR1仅完整且Math Verify通过的有理数轨迹；不宣称严格证明认证。支持最多50万条语料建设目标、4096步有界计划、CPU阶段恢复、实际已保存游标与计划游标分离。首次CI仅扫描最多2万条OpenMath并构建最多2000条的有界试训语料，固定1.5B数学底座、BF16两线程、64步计划首段16步、上下文1024，不自动晋级；尚无真实权重更新或数学能力增益结论。待专项运行核查后再追加真实成绩；不把数据规模、筛选量或配置步数当成实际训练。未使用付费资源。未来10万/30万/50万需真实筛选和算力，GPU精确续训仍待实现。

### 首次公开语料实跑与退出修复（2026-12-08）
[48096406175/job147583610825](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48096406175/job/147583610825) 依赖检查及3项专项测试通过；实际扫描OpenMathInstruct-2 4287条，准入2000条（非逐步证明认证），排除题哈希5671，语料SHA256 346a870a230c102c60561987b5c9bc09080102d836b63df7c7d479d680c35401。进程输出清单后在解释器退出阶段发生 PyGILState_Release fatal error，exit 134，未归档语料清单、训练步骤跳过、0次更新。修复为达到配额时显式关闭生成器和底层流，释放对象并GC，限制Arrow线程池，关闭Xet路径，增加提前关闭测试；保留原筛选门槛，重新运行同一有界试验。修复尚待实际CI确认，不声称已完成训练或数学提升。

### 公共大语料入口真实失败与修复（2026-12-08）
[48096406175](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48096406175) 单测通过，实际准入在远程数据流中出现 `Fatal Python error: PyGILState_Release`，退出134；未完成语料构建或权重更新。不能将其视为已训练2000条。OpenMath改用固定版本本地Parquet分片、串行128行批读取、扫描上限、无Arrow并行解码，避免原远程异步迭代路径；独立固定PyArrow22.0.0、关闭Xet并添加本地Parquet扫描测试。上游数据卡 https://huggingface.co/datasets/nvidia/OpenMathInstruct-2/blob/main/README.md 及分片目录仅作路径依据，运行时仍校验固定版本与许可。OpenR1仍为原流式候选，本次不启用。原生崩溃具体底层原因尚未独立定位，修复待真实验证，不声称已消除全部崩溃。

### 有效增益候选复验与量化结果
[证明条件偏好48094066338](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48094066338)：16步、968正确/504错误轨迹token、54.74秒、RSS4845308KiB；10题完整数值1→2，终答5→5，截断7→5，新增矛盾1，总生成277.98→268.21秒，开发候选但偏好胜出0/8，不能晋级。固定归档16183322437，权重9610835e97fc5f1b04adc48a72ef94c2a16adeedc76e968015b12262e80cec4c。新增固定归档及权重复核、原逐题评分复算、10道另编开发题（4同家族新参数、6跨家族），同一模型禁用/启用LoRA逐题交替评测，拒绝终答丢失、新截断、新矛盾，不重新训练此候选。完整证明仍需专家审查，未完成复验。
[四精度48091019589](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48091019589) 18题F16/Q4/Q5/Q8完整数值正确1/2/3/2，终答4/4/3/4，截断14/10/9/13，吞吐10.40/24.05/20.70/17.60 token/s，总生成321.84/134.96/144.38/190.79秒。三个量化精度均丢失原正确终答，全部拒绝晋级；Q4分级诊断9题1→2完整正确、终答3→3、重试7题、131.29→120.77秒，丢失原完整正确且新增截断，拒绝。不要把短生成或个别正确题数增长当成模型全面增益。
[断点48093117498](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48093117498) 实际4+4步恢复成功并保留初始基线，合成小模型位级等价单测通过；真实模型未做连续8步逐权重等价对照，不能声称真实位级相同。最终8题0→0完整正确，新截断，拒绝晋级。公开语料修复提交aa4a363触发YAML重复HF_HUB_DISABLE_XET错误，已去除重复键；并行旧配置任务仍存在，不视为新分片验证。

### 独立数学能力复验阻塞修正（2026-12-08）
[48097768435/job147588462169](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48097768435/job/147588462169) 已成功核对固定ZIP摘要、下载并执行原权重和训练记录审计（audit返回后进入cases），但新评测几何分布期望断言引用未定义F，NameError使独立推理未执行。修复为Fraction及精确有限和恒等式，增加10道新开发题构造、唯一性、历史分区隔离及6道跨家族参考终答单测；复用原固定归档，不重训。原开发成绩终答5→5、新矛盾1，不能晋级。公开语料本地Parquet试验[48097768451](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48097768451) 已启动，未重复开启。四精度及分级结论继续保持拒绝晋级，下一轮先评测合格权重再量化。此次修复与新增单测待实际CI，不宣称新数学增益。

### 便携全量数据中心
已新增五个公开数据源固定版本目录、全train分片扫描、SQLite事务断点与去重、两层公开质量标签、明确审核的本地Git题解入口、不可变训练窗口。Windows首次检查48102079858在导入SymPy时失败（专项环境缺依赖），修复依赖并增加窗口复验和五来源在线元数据专项。全量下载未在托管机执行，不声称已完成用户本机数据下载；同计划续训已支持，跨窗口自动累计尚未实现。公开原始数据和候选教师终答不等于独立证明审核。
