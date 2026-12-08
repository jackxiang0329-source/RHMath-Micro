# 实用数学文本入口和速度评测

第一阶段支持明确格式的中文题面：多项式定积分、高阶导数、低次实根、长除、等比级数、线性方程组、特征多项式、矩阵幂、满列秩最小二乘、严格正 Markov 转移矩阵平稳分布、正定二次型最优化、常系数一阶线性 ODE。矩阵分数用 JSON 字符串表示；表达式显式写乘号，限制为多项式。

```bash
python -m pip install -r requirements-academic.txt
python -m rhmath_micro.academic_text "求 (x-x^2)^2 在 [0,1] 上的定积分"
python -m rhmath_micro.academic_text "解初值问题 y'+(2)*y=2*x+1, y(0)=3"
python -m rhmath_micro.academic_eval
```

24 道公开开发样例与 7 道超域/歧义负例；比较事先给定的精确参考结果，逐题报告错误、耗时、P50/P95。部分样例与单元测试或以前公开开发题相同，不能称为独立秘密盲测。速度为热进程中 CPU 工具计算与路由，不含启动、模型规划、自然语言改写、图片或 Windows 真机。验收须后续扩大至真正未见的自然语言综合题，证明题另行评分。当前仅限所列模板和数学条件，非任意研究生难题。