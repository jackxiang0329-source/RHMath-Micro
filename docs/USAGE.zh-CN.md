# RHMath-Micro 使用与技术入口

## 1. 数学求解（工具/混合赛道）

```bash
python -m pip install -r requirements-academic.txt
python -m rhmath_micro.solve --question "求 x^2 在 [0,1] 上的定积分"
python -m rhmath_micro.academic_text "解初值问题 y'+(2)*y=2*x+1, y(0)=3"
python -m rhmath_micro.solve --request '{"operation":"rational_residue","parameters":{"numerator":"1","denominator":"x*(x-1)^2","point":1}}'
python -m rhmath_micro.academic_eval
```

受控运算覆盖多项式、定积分、矩阵、线性方程组、优化、复变留数、ODE、Markov、Bayes、递推、不等式及多步骤综合等；数学条件、定义域、大小和运算次数有限制，不执行任意代码。未知题返回未核验，不将工具成功或结构化候选视为原题正确。模型规划的 `candidate_only` 仍需核对原题语义。历史工具39类及公开样例成绩非纯模型能力，详见账本。

```bash
python -m rhmath_micro.local_math_assistant "求 x^2 在 [0,1] 上的定积分"
```

可选可信固定适配器 `--adapter-dir`，先走核验工具，未覆盖才生成待核验候选；默认不下载模型，显式 `--allow-model-download` 才联网。旧规划器适配器及产物来源：[原说明](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/LOCAL-MATH-ASSISTANT.zh-CN.md)。Windows端到端未验证。

## 2. 纯模型长推理

先安装CPU PyTorch及 `requirements-compare.txt`。默认仅缓存模型，下载需显式 `--allow-download`。

```bash
python -m rhmath_micro.long_reasoning --base minicpm --mode fast --question "你的数学题" --out ~/.rhmath-micro/long-result.json
```

自定义题默认general，`--task proof` 保留证明/反例及量词条件，`--task rational` 要求精确整数/分数。档位fast/standard/deep/max对应2K/8K/32K/64K最大输出预算；输出与输入之和必须满足底座上下文和缓存预算；64K实际生成未验证，不默认使用max。可用 `--threads` 和 `--max-seconds` 调整资源，后者逐token软限时，非模型加载硬超时。可信 `--adapter` 与 `--adapter-manifest` 成对指定，核验固定底座及权重，拒绝pickle。证明V2是受控形式化专项候选，非通用默认。

## 3. 自有仓库知识与训练数据

SQLite FTS5本地知识索引，固定Git commit、批准前缀、权利审核；跳过符号链接、评测路径与未知类型，SHA256去重。支持指定文本及经审核JSON字段，不执行仓库脚本；检索片段只作为有来源参考，不能自动当作证明或训练标签。

```json
[{"root":"/path/to/local/checkout","revision":"替换为真实40位commit","id":"analysis","rights_reviewed":true,"include_prefixes":["notes"]}]
```

```bash
python -m rhmath_micro.knowledge_index build --manifest ~/.rhmath-micro/sources.json --db ~/.rhmath-micro/knowledge.sqlite
python -m rhmath_micro.knowledge_index search --db ~/.rhmath-micro/knowledge.sqlite --question "一致收敛与积分交换"
python -m rhmath_micro.solve --question "一致收敛与逐项积分的条件" --knowledge-db ~/.rhmath-micro/knowledge.sqlite
```

本地JSON训练记录字段：root、revision、path、pointer、question_field、solution_field、reviewed_sha256、rights_reviewed=true、math_reviewed=true、partition=train。reviewed_sha256为JSON [题目,解答] UTF-8（ensure_ascii=False、separators=(",",":")）的SHA256。TeX仅接受相邻平衡不嵌套exercise/solution，拒绝注释、外部输入、图形依赖，不编译；discover只输出候选索引与哈希，build须人工审阅。兼容local_sft训练格式。私有原始资料、索引、凭据与权重均不得上传。

## 4. 模块索引（详细旧命令按需查阅）

| 类别 | 主要模块/资料 |
|---|---|
| 课程精确工具 | academic、academic_text、academic_advanced、solve；[基础](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/ACADEMIC-USAGE.zh-CN.md)、[高级](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/ACADEMIC-ADVANCED.zh-CN.md)、[综合](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/ACADEMIC-COMPOSITE.zh-CN.md) |
| 语义与混合 | academic_planner、planner_adapt、planner_transfer、local_math_assistant；[规划](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/ACADEMIC-PLANNER.zh-CN.md)、[混合](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/HYBRID.zh-CN.md) |
| 数学证书与证明 | certificates、certificate_search、proof_search、Lean/mathlib、Herald；[证书](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/CERTIFICATES.zh-CN.md)、[Lean](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/LEAN-VERIFICATION.zh-CN.md)、[外部证明](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/EXTERNAL-PROOF-BENCHMARK.zh-CN.md) |
| 纯模型训练 | reasoning_adapt、process_adapt、assumption_adapt、cloud_train、openmath_distill、openr1_long_curriculum；[推理](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/REASONING-ADAPT.zh-CN.md)、[条件](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/ASSUMPTION-ADAPT.zh-CN.md)、[纠错](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/PROCESS-ADAPT.zh-CN.md)、[强教师](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/OPENMATH-DISTILL.zh-CN.md)、[长推导](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/OPENR1-LONG.zh-CN.md) |
| 偏好与验证 | proof_v2_preference、proof_v2_replay、proof_preference_transfer；[偏好](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/PROOF-V2-PREFERENCE.zh-CN.md)、[重载](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/PROOF-V2-REPLAY.zh-CN.md)、[迁移](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/PROOF-PREFERENCE-TRANSFER.zh-CN.md) |
| 本地知识 | knowledge_index、local_sft、local_tex_sft；[资源](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/OPEN-RESOURCES.zh-CN.md)、[JSON](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/KNOWLEDGE-JSON.zh-CN.md)、[TeX](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/LOCAL-TEX-SFT.zh-CN.md) |
| 评测与部署 | math_backbone_probe、long_reasoning、ugmath_scalar_eval、local_trainer；[底座](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/MATH-BACKBONE-PROBE.zh-CN.md)、[大学评测](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/UGMATH-EVAL.zh-CN.md)、[长推理](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/LONG-REASONING.zh-CN.md) |

完整旧技术说明见[历史目录](https://github.com/jackxiang0329-source/RHMath-Micro/tree/601bd14b557645ee264d15cd16640974616cf408/docs)，当前命令与参数以实际模块 `--help` 和[统一训练手册](LOCAL-TRAINING.zh-CN.md)为准。
