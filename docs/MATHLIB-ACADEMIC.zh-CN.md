# Mathlib 研究生数学证明第一阶段

复用 Mathlib4 Apache-2.0 数学库，固定 v4.19.0、提交 c44e0c8ee63ca166450922a373c7409c5d26b00b；与已有 Lean 4.19.0 一致。引用官方 [仓库](https://github.com/leanprover-community/mathlib4/tree/v4.19.0) 和 [依赖配置](https://github.com/leanprover-community/mathlib4/wiki/Using-mathlib4-as-a-dependency)。单独 CI 克隆上游固定版本、只请求所需模块缓存，不改旧 core Lean 流水线。禁止执行任意用户/模型 Lean 源码。

新增八个可信一般命题：二维 Cauchy 不等式、平方函数凸性、Young 型不等式、逆三角不等式、范数 Lipschitz 性、范数空间线性组合估计、群同态核封闭与核平凡推出单射。不是新数学定理，也不是模型独立生成证明。必须实际编译、检查公理依赖且不含 sorryAx，才能记录通过。依赖下载、编译和证明结果尚待 CI；不能以提交替代验证。后续扩展实分析、测度与泛函分析证明以及受控模型策略选择。