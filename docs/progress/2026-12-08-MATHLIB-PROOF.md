# Mathlib 与一般多项式证明、外部数学评测实测审计

## 已真实完成
- [Mathlib CI](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48011495809)：固定 Lean/Mathlib 4.19.0 成功，八个一般性命题全部内核通过，仅 propext、Classical.choice、Quot.sound 标准公理，无 sorryAx。首次 [失败记录](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48011234366) 是范数表达式绝对值后紧邻乘号语法错误，已修复。八个证明为人工编写，不是神经模型独立解题。
- 多变量有理系数多项式恒等式、二次多项式精确平方消元、带非负/等式前提的平方和证书三类新增运算。课程运算类型从 29 增至 32（包含三类证明操作）。首次 [失败 CI](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48011403342) 指数 AST 节点类型误用，修复后 [课程专项](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48011495746) 34/34，旧公开参考 41/41、负例 15/15。不是一般研究生解题准确率。
- [外部数据真实审计](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48011696991)：MA-ProofBench 173727 字节，Git blob 0d8d3caf85923a72722c379e7f6635084f0814cc，SHA256 d74787f0e644a1111bf2c6dcae19b6b8d9196d8afd958d049377d11848065535，200 条/200 个不同形式化字符串，本科博士各100，Lean 4.28.0。只输出元数据，未运行外部代码、训练或检索入库。ProofNet-Verified 已登记版本候选，未实测。
- 新增中文不等式、恒等式及四类既有组合工具入口；[首次 CI](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48011841435) 三角形区域加号正则未转义，拒答而非错误作答，已修复。复测 [课程专项](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48011976942)、[完整 CI](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48011977116)。写入本记录时已确认专项 36 项、完整 86 项通过（若复测未完则沿用此前已核实值）。

## 未完成与验收
仍未取得通用神经模型能力提升。私有仓库沿此前本地索引方式，不将实际题库发布到公开仓库；本轮未实际索引用户全部仓库或训练外部语料。一般四次及以上不等式自动证书搜索、自由题面语义对齐、实分析与泛函完整证明、外部 200 道真实证明评测（须独立 Lean 4.28 环境）、Windows 16GB 端到端延迟未完成。不以未解前沿数学为验收。优先通用规划及可验证求解，不能通过累加测试数量夸大模型准确率。