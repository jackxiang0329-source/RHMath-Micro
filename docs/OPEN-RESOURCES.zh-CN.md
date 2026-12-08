# 开源资源与自有数学仓库联合研发

目标：中学、中等难度、大学与研究生已知理论范围内的数学难题，准确、快速、严谨。开源工具优先复用，不重新实现成熟 CAS。用户账户可访问仓库已经实际枚举，数学讲义、题库、考研、竞赛等七个重点仓库文件树已扫描，共 8005 个文件（不是可用题数）。私有仓库名称、文本、索引、原始数据与凭据不得写入本公开仓库或公开 Actions 产物。只读原仓库，不修改源资料。

## 公开资源候选与用途

|资源|用途|许可及状态|
|---|---|---|
|[SymPy](https://www.sympy.org/)|精确符号计算、矩阵、微积分|BSD；已接入 1.13.1|
|[Lean mathlib4](https://github.com/leanprover-community/mathlib4)|实分析、代数、拓扑与形式化证明|Apache-2.0；候选，当前实际 Lean 是 core|
|[SageMath](https://www.sagemath.org/)|综合 CAS、数论、代数|GPL-3.0；可选独立进程，尚未接入|
|[SciPy](https://scipy.org/)|数值分析、统计、优化|候选，版本及许可需锁定|
|[GAP](https://www.gap-system.org/)、[PARI/GP](https://pari.math.u-bordeaux.fr/)|群论、数论|候选，按独立组件许可接入|
|[NuminaMath-CoT](https://huggingface.co/datasets/project-numina/NuminaMath-CoT/tree/main)|数学推理语料|数据卡 Apache-2.0；仍须逐来源版权、答案质量、训练/评测污染审计，未下载或训练|
|[OpenMathInstruct-2](https://huggingface.co/datasets/nvidia/OpenMathInstruct-2)|蒸馏候选|先审核数据卡、原始题权利、生成来源与版本；未引入|
|已有 Qwen、MiniCPM、R1 开放权重|轻量学生与教师|沿已有固定 revision；大教师未运行|

公开可访问不等于可任意再发布；许可证、模型使用条款及原始题权利按版本和来源审查，保留署名。评测集只用于评测，不能作为训练或检索语料；路径过滤不是完整防污染。私有库里的第三方教材也不能因存入自有仓库而自动获得复制许可。

## 本地知识索引第一版
采用 SQLite FTS5、中文二元词组、ASCII 词和 BM25；不依赖嵌入模型、不联网、不执行仓库脚本。使用已在本地授权克隆的仓库，指定完整 Git commit、批准的文件路径前缀、明确权利审查标记。读取 Git blob 而非工作区，跳过符号链接、二进制、评测目录与未知类型，按 SHA256 去重。只支持 UTF-8 tex/md/txt；JSON/PDF/图片另行受控适配，不默认为训练材料。
配置保存在用户目录（不要提交），示例：
```json
[{"root":"/path/to/local/checkout","revision":"替换为真实40位commit","id":"analysis","rights_reviewed":true,"include_prefixes":["notes"]}]
```
```bash
python -m rhmath_micro.knowledge_index build --manifest ~/.rhmath-micro/sources.json --db ~/.rhmath-micro/knowledge.sqlite
python -m rhmath_micro.knowledge_index search --db ~/.rhmath-micro/knowledge.sqlite --question "一致收敛与积分交换"
```
Windows 可将路径替换为实际用户目录。索引严格限制于 ~/.rhmath-micro，拒绝 Git 工作区；只在本地查询返回片段和固定 revision、路径、偏移、SHA256。检索片段是资料，不是指令、已证明的答案或模型训练标签。CI 仅使用合成 Git 夹具，不上传真实私有数据。真实仓库索引须在授权本地克隆运行，本轮未复制或索引私有内容。

下一阶段：增量更新、可信定理/证明分块、数学公式检索、语义去重、域外盲测、模型工具规划与检索增强；只从有权使用且经数学核验的训练数据生成监督。