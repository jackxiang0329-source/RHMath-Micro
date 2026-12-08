# RHMath-Micro

面向 16GB 内存电脑的中文数学专用模型研发。目标是通过真实、隔离评测挑战 DeepSeek V4.1 Flash；尚无超越结论。

- [单机16GB研发与部署规范（最新）](docs/SINGLE-PC-16GB.zh-CN.md)
- [研发总纲](docs/DEVELOPMENT.zh-CN.md) · [持续研发规范](AGENTS.md) · [实验账本](docs/EXPERIMENT-LEDGER.zh-CN.md)
- [从零初始化实验](docs/EXPERIMENTS.zh-CN.md) · [开源底座 LoRA](docs/ADAPT.zh-CN.md) · [MiniCPM5 专项](docs/MINICPM5-RESEARCH.zh-CN.md)
- [统一底座对照](docs/COMPARE.zh-CN.md) · [精确数学工具](docs/TOOL-BASELINE.zh-CN.md)
- [数学证书](docs/CERTIFICATES.zh-CN.md) · [候选搜索](docs/CERTIFICATE-SEARCH.zh-CN.md) · [图论与可验证奖励](docs/VERIFIABLE-REWARD.zh-CN.md)
- [DPO](docs/DPO.zh-CN.md) · [神经符号混合系统](docs/HYBRID.zh-CN.md)
- [联合模型选型](docs/DISTILLATION-STRATEGY.zh-CN.md) · [教师学生蒸馏](docs/DISTILLATION-PIPELINE.zh-CN.md)
- [Lean 4 形式化核验](docs/LEAN-VERIFICATION.zh-CN.md) · [真实成功日志](docs/progress/2026-12-08-LEAN-VERIFIED.md)
- [非模板数学迁移开发评测](docs/TRANSFER-EVAL.zh-CN.md) · [DPO 与蒸馏审计](docs/progress/2026-12-08-A0004-DISTILL.md)

保留 Scratch、Adapt、Hybrid、Distill。Qwen3-0.6B 与 MiniCPM5-1B 已真实 CPU LoRA 与 DPO，独立证书生成尚未改善；混合工具与受控中文路由均实测 300/300，仅限受控题型。累计 2600 条程序化课程、1200 对合成偏好（部分重合），另有 24 道非模板开发题。最新 35 项 Python 测试通过；Lean 4 个通用引理及 30 个闭合算术命题已真实通过，不能等同一般数学定理或竞赛证明。R1 教师采样在途，学生训练受质量及权利门槛限制。尚未证明竞赛能力、全域泛化、Windows 16GB 真机适配或超越 DeepSeek。

## 当前产品目标：实用数学快而准

优先中等难度、中学、大学与研究生已知理论难题，不以未解前沿猜想为验收。能以精确工具求解的题优先低延迟路径。
- [实用数学研发总纲](docs/ACADEMIC-ROADMAP.zh-CN.md)
- [中文课程数学入口](docs/ACADEMIC-USAGE.zh-CN.md)
- [真实课程评测](docs/progress/2026-12-08-ACADEMIC-VERIFIED.md)
- [自主微型策略研究](docs/TINY-PROOF-POLICY.zh-CN.md)

首批 12 类受控运算，24/24 参考样例、7/7 超域拒答；热进程 P50 0.915 ms，P95 32.89 ms，仅 Linux 符号工具，不含神经模型、启动、自由题面识别；非通用研究生数学成绩。

## 开放数学资源联合研发
- [开源工具、公开数据与自有仓库接入](docs/OPEN-RESOURCES.zh-CN.md)
- [八类高阶数学工具](docs/ACADEMIC-ADVANCED.zh-CN.md)
- [统一数学求解入口](docs/UNIFIED-SOLVER.zh-CN.md)
- [本轮真实实验审计](docs/progress/2026-12-08-OPEN-ACADEMIC.md)

课程模块现有 20 类受控数学运算（12+8）；本地知识索引与统一入口通过测试，最新完整 64/64、专项 18/18。24 道既有参考题仍全部正确，不能视为全领域难题准确率。三底座迁移开发题严格评分 Qwen 1/12、MiniCPM 1/12、R1 0/12；R1 教师准入 0/6，未启动学生蒸馏。私有资料只在授权本地环境索引，不进入公开仓库。

## 高阶中文与多步骤综合工具
- [高阶中文入口及五类新运算](docs/ACADEMIC-EXTENDED.zh-CN.md)
- [四类多步骤综合求解](docs/ACADEMIC-COMPOSITE.zh-CN.md)
- [自有 JSON 资料本地字段索引](docs/KNOWLEDGE-JSON.zh-CN.md)
- [真实新增评测与修复记录](docs/progress/2026-12-08-COMPOSITE-KNOWLEDGE.md)

课程模块现为 29 类受控运算；新旧公开开发样例 41/41，拒答 15/15；专项课程 29 项、知识索引 4 项、已核实完整基础 77 项测试通过。新高阶文本 P50 1.595 ms，结构化综合 P50 0.890 ms，非神经模型、非盲测、非 Windows 真机结果。真实私有知识索引与一般数学语义规划仍待完成。

## Mathlib 与多变量数学证明
- [Mathlib4 本科研究生证明](docs/MATHLIB-ACADEMIC.zh-CN.md)
- [多变量多项式证明证书](docs/POLYNOMIAL-PROOF.zh-CN.md)
- [外部本科与博士证明评测](docs/EXTERNAL-PROOF-BENCHMARK.zh-CN.md)
- [本轮实测与错误修复](docs/progress/2026-12-08-MATHLIB-PROOF.md)

Mathlib 4.19.0 真实核验八个一般性命题，无 sorryAx。32 类受控课程运算含三类多项式证明操作；已核实完整 86 项测试通过。MA-ProofBench 200 条实际数据完整性审计通过，但尚无模型证明成绩。未改变既有隐私和训练隔离原则。

## 一般数学证明及语义规划
- [外部本科博士证明搜索](docs/EXTERNAL-PROOF-SEARCH.zh-CN.md)
- [一般多项式非负证明](docs/GENERAL-POLYNOMIAL-PROOF.zh-CN.md)
- [一般线性方程组](docs/GENERAL-LINEAR-SYSTEM.zh-CN.md)
- [本地数学语义规划](docs/ACADEMIC-PLANNER.zh-CN.md)
- [真实实验审计](docs/progress/2026-12-08-GENERAL-PROOF-PLANNER.md)

35 类受控运算，100/100 完整测试，48/48 课程专项。外部本科/博士固定策略基线 0/12，Mathlib 4.28 环境实际完成；语义规划仅返回待核验候选。真实 Qwen 规划实验仍在运行，未取得结果。

## 语义规划专项训练与通用表达式
- [数学计划专项LoRA](docs/PLANNER-ADAPT.zh-CN.md)
- [外部证明目标分解及诊断](docs/EXTERNAL-PROOF-DIAGNOSTICS.zh-CN.md)
- [实有理不等式完整解集](docs/RATIONAL-INEQUALITY.zh-CN.md)
- [教材记号适配](docs/MATH-NOTATION.zh-CN.md)
- [本轮真实实验记录](docs/progress/2026-12-08-PLANNER-TRAINING.md)

36类受控数学运算，完整111/111、课程专项53/53、公开参考41/41、拒答15/15。Qwen原始规划正确1/12、超域错误候选2/4，96条专项计划LoRA和12道外部证明分解实验已启动但未核实完成，不宣称神经模型正确率提升。私有资料与评测隔离原则不变。

## 已训练数学规划器与本地助手
- [专项训练真实结果](docs/progress/2026-12-08-PLANNER-SUCCESS.md)
- [固定权重迁移评测](docs/PLANNER-TRANSFER.zh-CN.md)
- [本地数学助手入口](docs/LOCAL-MATH-ASSISTANT.zh-CN.md)
- [一般有限随机过程](docs/MARKOV-GENERAL.zh-CN.md)
- [教材公式入口](docs/FORMULA-INPUT.zh-CN.md)
- [外部证明策略对照](docs/EXTERNAL-PROOF-POLICY.zh-CN.md)

96条LoRA真实训练成功，原开发集候选正确1/12→10/12、错误负例2/4→0/4，评测时间72.63→60.52秒；非盲测或原题语义认证。外部固定分解策略1/12，博士0/6；39类受控运算，61项课程专项，已核实完整125项测试通过。新迁移评测与证明策略对照在途，模型真实本地入口、私有资料全量索引和Windows端到端仍待验证。

## 模型本体数学理解与推理专项
- [真实模型迁移及纯推理训练记录](docs/progress/2026-12-08-MODEL-REASONING.md)
- [纯模型分步推导/答案监督对照](docs/REASONING-ADAPT.zh-CN.md)
- [开放证明语料审计](docs/OPEN-PROOF-CURRICULUM.zh-CN.md)
- [自有仓库离线SFT](docs/LOCAL-SFT.zh-CN.md)

固定规划权重新题候选正确2/12→7/12，错误负例2/6→0/6，评测耗时142.50→120.63秒；非纯模型成绩。两组128条纯模型训练已启动但尚未核实结束。Herald 44553条真实审计、44470条初筛候选、准入训练0。完整131/131通过，私有题解训练入口已实现但真实数据未运行。新外部10题证明两种固定策略均0/10，优先模型本体而非扩充规则。

## 纯模型训练复验与正式开放证明监督
- [本轮真实实验报告](docs/progress/2026-12-08-PURE-REASONING-PROOF.md)
- [Herald 内核复验](docs/HERALD-VERIFIED.zh-CN.md) 与 [正式证明 LoRA](docs/HERALD-ADAPT.zh-CN.md)
- [三底座同预算比较](docs/MATH-BACKBONE-PROBE.zh-CN.md) 与 [数学专用1.5B推理微调](docs/MATH-REASONING-ADAPT.zh-CN.md)
- [UGMathBench 外部大学数学评测](docs/UGMATH-EVAL.zh-CN.md)

Qwen3-0.6B 的128条仅答案/分步推理两组均0/16；格式改善但未证明纯模型数学能力提升。三底座256token比较均0/8且截断多，不能据此选择最终底座。Herald实际内核通过65条（46训练/19开发、7学科），证明LoRA及外部大学评测、数学专用1.5B训练已启动，尚无完成结果。完整138项测试已核实，最新配置复测在途。

## 开放强教师蒸馏与证明迁移
- [本轮真实实验审计](docs/progress/2026-12-08-TEACHER-PROOF-TRANSFER.md)
- [405B开放教师蒸馏](docs/OPENMATH-DISTILL.zh-CN.md)
- [固定证明权重迁移](docs/HERALD-TRANSFER.zh-CN.md)
- [自有LaTeX本地题解训练](docs/LOCAL-TEX-SFT.zh-CN.md)

Herald 46条、92步证明LoRA真实完成，19题开发集内核通过0→4（含格式学习），不等于一般证明能力。UGMathBench 15变体纯模型0.6B正确2、1.5B正确0且全部截断；不以此确定最终底座。已核实142项完整测试通过。405B公开教师首次下载失败已修复并复测，新证明迁移与1.5B训练在途。自有私有资料已实际盘点但未训练，继续遵守本地审阅与隔离。

## 证明继续训练与纯推理错误复核
- [本轮真实实验审计](docs/progress/2026-12-08-PROOF-CONTINUATION.md)
- [扩大已核验证明继续训练](docs/HERALD-EXPAND.zh-CN.md)
- [纯模型失败输出复核](docs/REASONING-ERROR-AUDIT.zh-CN.md)

固定证明权重在新11题迁移0→1通过内核；旧19题0→4。强教师读取12000条，79训练16开发，未达96条训练门槛，冻结实际版本并扩大60000扫描。历史两组纯数值微调各0/16，替代格式复核未挽回正确答案。144项完整测试通过。扩大证明、强教师和1.5B训练仍在途，未核实新权重收益。

## 64K深度数学推理目标
- [长推理预算与本地入口](docs/LONG-REASONING.zh-CN.md)
- [真实2K预算探测](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48025460088)
- [本轮研发记录](docs/progress/2026-12-08-LONG-REASONING.md)

新增2K/8K/32K/64K显式推理档和实际底座配置、总序列及BF16 KV估算检查；不强行修改位置编码。MiniCPM5-1B为128K窗口候选，64K输出入口已实现但未完成64K真实生成或Windows性能验证；Qwen3-0.6B与Qwen2.5-Math-1.5B按官方32K/4K限制。三组纯模型2K探测已启动，数学准确率和速度待实测。本轮完整基础CI 147/147 通过。

## 证明V2实际权重收益与长数学过程训练
- [本轮真实训练审计](docs/progress/2026-12-08-PROCESS-LONG-PROOF-V2.md)
- [证明V2候选权重清单](models/proof-v2.json)
- [数学过程纠错专项](docs/PROCESS-ADAPT.zh-CN.md)
- [OpenR1长推导训练](docs/OPENR1-LONG.zh-CN.md)

证明续训156步真实完成，旧开发4/19→7/19、旧迁移1/11→3/11、新开发1/7→3/7，生成累计时间下降31.4%；受限形式证明，非通用研究生能力。1.5B数值推理512预算前后0/8且全截断。三组2K长推理均1/2，MiniCPM实际配置窗口131072；64K真实生成未验证。151项完整测试通过。纠错、OpenR1、405B强教师任务仍运行，未核实新训练收益。优先模型数学能力与完整推导，不以工具准确率替代。

## 长推导实际数据与Proof-V2独立低内存重载
- [本轮真实实验报告](docs/progress/2026-12-08-LONG-TRACE-PROOF-REPLAY.md)
- [Proof-V2独立重载及精度对照](docs/PROOF-V2-REPLAY.zh-CN.md)
- [真实多策略证明继续训练](docs/HERALD-MULTISTEP.zh-CN.md)

OpenR1首批1000题真实审计304候选（训练242、开发62），短桶仅4未通过训练门槛；固定版本扩大4000题复测。Proof-V2 BF16新进程37题内核状态全部复现、13/37通过、生成44.42秒、峰值2.53GiB；FP32独立对照仍在途，不宣称确定加速比。新增多策略完整证明训练，155项基础测试通过，真实准入及权重效果待验收。强教师、纠错任务仍运行；64K真实生成和通用数学能力未达标或未验证。

## 证明真实失败偏好与低内存精度验收
- [本轮真实研发记录](docs/progress/2026-12-08-PROOF-PREFERENCE-DEPLOYMENT.md)
- [V2失败证明DPO](docs/PROOF-V2-PREFERENCE.zh-CN.md)
- [通用数学/证明长推理入口](docs/LONG-REASONING.zh-CN.md)

FP32/BF16独立重载37题均13通过、37内核状态一致；生成68.03→44.42秒，峰值RSS4.89→2.53GiB，独立托管Linux任务非受控同机基准。新增V2实际失败偏好训练及本地训练权重长推理入口，159项完整基础测试通过，训练及64K实际生成待验收。保留纯模型训练核心目标，不将代码测试数或工具正确率当作数学能力。

## 定理假设理解、长轨迹实际训练与真实错误偏好
- [本轮实测研发记录](docs/progress/2026-12-08-ASSUMPTION-LONG-PREFERENCE.md)
- [成对定理假设课程](docs/ASSUMPTION-CURRICULUM.zh-CN.md) / [模型微调](docs/ASSUMPTION-ADAPT.zh-CN.md)
- [V2-DPO实验权重](models/proof-v2-dpo.json) / [新模块迁移](docs/PROOF-PREFERENCE-TRANSFER.zh-CN.md)
- [OpenR1首批实际训练权重](models/openr1-pilot.json)

真实多步证明94步0/6→0/6，旧短证明7/19保留；16步DPO历史37题13→15但新增6、丢失4，暂不替代V2。OpenR1实际扫描4000、候选1226、真实16步20701监督token，4题2→2，无准确率增益。新定理假设96训练24开发6跨家族迁移课程审计通过，专项SFT与DPO固定权重新题迁移在途，165项基础测试通过。未验收64K实际生成、私有资料训练及通用数学能力。持续优先模型本体，避免以工具或代码测试成绩代替数学能力。


## 单机16GB分级模型路线（用户确认）
Lite 0.6B–1B 当前主线，Core 1.5B–2B 中长期主力候选，Advanced 3B–4B/Pro 7B–8B 条件性探索、量化部署。优先模型本体数学知识内化、过程推理与长证明；不默认增购硬件或算力。Windows/Linux 无依赖内存预检：`python -m rhmath_micro.resource_preflight --planned-gib 7 --reserve-gib 3`。预检不代表真实训练成功，详细预算、训练方法和 DeepSeek 对照见 [统一规范](docs/SINGLE-PC-16GB.zh-CN.md)。


## GitHub / Windows 双轨训练
[本地持续训练与硬件保护](docs/LOCAL-TRAINING.zh-CN.md)：本地私有SFT新增阶段权重保存、资源软停止及显式父权重热启动；未实现精确断点恢复、自动温度保护或Windows真机验证。GitHub继续合规有界实验，模型效果按独立评测决定。


## 免费GPU多平台训练
[云端协作研发规范](docs/CLOUD-TRAINING.zh-CN.md) · [Colab Notebook](notebooks/RHMath-Micro-Colab.ipynb) · [Kaggle Notebook](notebooks/RHMath-Micro-Kaggle.ipynb)。新增统一CPU/CUDA LoRA、单卡QLoRA候选入口与阶段热启动、配对开发评测。尚无真实GPU结果，不自动使用付费资源或公开发布权重。


## Windows本地训练管理器（初版）
[本地安装与运行](docs/WINDOWS-TRAINER.zh-CN.md)：Windows PowerShell 安装脚本及 bat 启动入口、轻量公开SFT、内存/磁盘/RSS软停止、显式权重热启动。免费GPU备用，不依赖付费算力。未验证本机真实训练，温度与精确恢复仍待实现。


## 有效数学学习门槛
[训练收益与权重晋级规范](docs/TRAINING-GAIN.zh-CN.md)：逐题得失、分学科退化、完整性和速度候选；保守更新、后评测预算预留、阶段哈希复核。开发候选不自动晋级，最新长推导与强教师退化权重不采用。
