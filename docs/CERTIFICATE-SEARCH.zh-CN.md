# 有界证书候选搜索

A0003 训练提供结构化数学证书。独立搜索模块尝试首个贪心候选及后续采样候选，最多指定候选数和生成 token 数；只接受通过独立数学条件核验的证书，不读取参考答案或参考推导。全部失败时返回 unverified，不伪造答案。证书通过不意味着其前面的自由文本证明正确。

```bash
python -m unittest discover -s tests -p 'test_certificate_search.py' -v
python -m rhmath_micro.certificate_search --base minicpm --candidates 4 --out artifacts/search.json
# 可另行指定已核验的本地 --adapter 路径
```

评测报告同时记录首候选正确率、搜索后证书通过率、实际总 token 和耗时，严格区分纯模型与验证器辅助搜索。仍使用开发集，不是盲测。当前搜索代码与测试已提交；真实模型搜索应待 A0003 结果审计后按统一预算执行，未宣称实测收益。
