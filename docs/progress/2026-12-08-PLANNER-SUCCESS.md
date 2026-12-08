# 数学规划专项LoRA成功、外部证明首次通过与本地求解入口

## 真实模型结果
[96条专项LoRA训练](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48013857588)，job 147298034119，commit ceb5771cab0e9adbf86c923545b45f8ad7ec7727，成功。固定 Qwen3-0.6B revision c1899de289a04d12100db370d81485cdf75e47ca，72正例、24拒答；1146880可训练参数，训练286.367312597秒，首/末单步损失0.8962911367/0.0004611052（不同训练样本，不是验证损失）。峰值RSS5346060 KiB。
|同集指标|微调前|微调后|
|---|---:|---:|
|候选答案正确|1/12|10/12|
|精确计划|1/12|9/12|
|可执行候选|3/12|11/12|
|负例错误候选|2/4|0/4|
|截断|1|0|
|生成token|626|495|
|累计评测秒|72.625875177|60.522178518|
模型权重4602248字节；SHA256 a91e23b0e0594576ce48ee03b8d7dbf454481e948b1cdd2a12cc0d1e1d1737a9；训练文件 SHA256 0f284667b98f60d8c346dabd9b36a97223886751d5fa0130ee22edb75465b0f1；首个开发题重载一致。产物16146597757，归档4259521字节，查询时未过期，14天保留。哈希来源原日志，本记录尚未独立重算。相关公开开发集、样本很少；不能宣称通用数学83.33%正确率。11个可执行候选中仍有1个错误，工具核验不等于语义核验。

## 外部证明
[目标分解实测](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48013991636)，12道固定题：本科1/6、博士0/6，累计263.558547768秒，9搜索失败2超时，正控制通过。通过题ID1，日志含Real.lipschitzWith_sin和Real.lipschitzWith_cos，标准公理白名单通过。原基线0/12、122.652331591秒，分解改善通过数但速度下降；非神经证明、非独立泛化评测。新策略对照首次 [选题失败](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48015030960)，真实数据中本科算子理论和博士数列级数缺少新合规题面，不放宽输入规则。改为10道新题（每学段5道）、同预算、交替顺序对照；[修复实验](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48015641463) 记录时正在运行。

## 新功能与真实质量
新增一般有限Markov链完整平稳分布族、首次到达时间期望方差（可约、周期链均纳入适用条件）及多项式曲线面积，课程运算36→39。教材公式定积分、留数及联立方程入口；先后两次CI发现LaTeX分数正则和美元定界符处理错误，均已修复：[失败一](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48015426492)、[失败二](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48015641727)、[修复专项](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48016039941) 61/61，旧参考41/41，拒答15/15，旧三组热进程P50 1.1819965、1.30066、0.703354ms；非神经端到端。完整CI [122项](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48016040085)，新增本地助手后 [最新运行](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48016243872)，本记录写入时已核实完整125项通过。最新本地助手使用模拟模型进行逻辑验证，真实模型加载和Windows尚未实测。固定LoRA仅在无法直接核验时加载，返回待核对的候选，不自动认证原题。
[新18题固定权重迁移](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48016040007)：12正例6负例，新题与训练及原开发题精确隔离检查通过，已进入实际模型评测，暂未核实结果。禁止训练迁移集或把候选当成已验证原题答案。

## 尚未完成
未取得通用研究生难题正确率；未全量索引真实私有仓库或新增外部语料训练。本轮继续复用已接入的公开模型、SymPy与Mathlib及公开外部评测，不将未经审核的私有或第三方原文写进公开库。待固定权重迁移成绩、证明策略对照、进一步高阶证明语义和量化、Windows16GB端到端测试。