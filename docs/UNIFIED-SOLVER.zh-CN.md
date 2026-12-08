# RHMath-Micro 统一数学求解入口

本地优先，无付费 API、无需模型启动。对于明确支持的文本，按完整题意解析后调用精确数学工具；结构化请求只允许固定数学运算与有限参数。旧证书工具与新的课程工具共用入口。无法验证时可以查询用户本地知识库，返回带来源的参考片段，但不自动将其当作答案，不调用网络或模型。复杂自然语言语义规划、图像与 PDF、完整证明仍待接入；任何模型提议的结构化参数都需要独立语义核对，不能把工具结果冒充原题的正确解答。

```bash
python -m pip install -r requirements-academic.txt
python -m rhmath_micro.solve --question "求 x^2 在 [0,1] 上的定积分"
python -m rhmath_micro.solve --request '{"operation":"rational_residue","parameters":{"numerator":"1","denominator":"x*(x-1)^2","point":1}}'
python -m rhmath_micro.solve --question "一致收敛与逐项积分的条件" --knowledge-db ~/.rhmath-micro/knowledge.sqlite
```

每次返回路线、状态、数学核验条件、LaTeX（新工具）、耗时；参考资料只在未核验状态出现。耗时不包括 Python 冷启动。专项和全量测试以真实 CI 为准。
