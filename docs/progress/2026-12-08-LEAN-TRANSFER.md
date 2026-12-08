# Lean 与迁移评测开发记录

- [首轮 Lean CI](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48004213230)：Lean 4.19.0 安装成功，Python 导出测试 2 项通过；三个通用引理（公因数线性组合、Bézout 公因数、两边势函数）通过检查。第四个引理引用核心 Lean 不存在的 List.Forall₂，编译失败并出现 sorryAx。此失败不计为正式证明；生成的 30 个命题尚未编译。
- 修复：自定义 PointwiseLE 逐项关系，重新运行。使用 Lean 标准公理 propext/Quot.sound 不等于额外引入未证数学假设；要求最终无 sorryAx、无编译错误。
- [基础 CI](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48004213094)：33 项测试通过（含 Lean 导出器，不等于 Lean 内核通过）。
- 新增 24 道六领域迁移开发题及独立答案核验。首轮模型评测默认每类两道，手动触发；尚未运行，不当作竞赛盲测。
- [三底座对照](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48003554984)：Qwen 0/6，0 截断，373 tokens，37.8577 秒，5051096 KiB；MiniCPM 0/6，4 截断，2088 tokens，258.8061 秒，6924984 KiB。R1 教师试采样尚运行，学生训练继续受质量门槛约束。以上不代表模型最佳数学能力。
