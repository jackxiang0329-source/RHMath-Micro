# 高阶数学工具第二阶段

在 12 类精确工具基础上，新增八类受控结构化数学运算：
- 复变函数：有理函数在有理点的留数，先约分，再用局部 Taylor 系数递推，极点阶数上限 8。
- 凸优化：正定 Hessian、独立等式约束的二次规划，KKT 条件验证。
- 常微分方程：齐次二阶常系数方程，实特征根（含重根），残差和两个初值核验。
- 随机过程：有限马尔可夫链首次到达时间，目标可达性及一步分析核验。
- 抽象代数：小素数域多项式扩展欧几里得，首一 gcd、Bézout 恒等式和整除验证。
- 高等代数：有理特征值且可对角化矩阵的特征基，验证 AB=BD、基可逆及特征多项式。
- 概率统计：有限离散 Bayes 更新，证据非零、后验归一化。
- PDE：有限正弦初值的齐次 Dirichlet 热方程（区间 [0,pi]），直接验证偏微分方程、初值与边界。

均使用已有 SymPy 精确算术，限制矩阵和多项式规模，未解析任意代码。校验为指定数学子域内的条件和恒等式，不是一般定理的 Lean 全文证明；不能宣称解决任意研究生难题。暂为结构化 JSON 入口，下一步接入中文题面与工具规划。
```bash
python -m pip install -r requirements-academic.txt
python -m unittest discover -s tests -p 'test_academic_advanced.py' -v
python -m rhmath_micro.academic_advanced --request '{"operation":"rational_residue","parameters":{"numerator":"1","denominator":"x*(x-1)^2","point":1}}'
```
实测以 CI 日志为准；不能将单元测试准确率当作独立真实难题成绩。