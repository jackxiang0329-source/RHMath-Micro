# 数学证明证书课程 V1

解决前期短答案 SFT 只优化格式的问题。以可独立验真的结构化证书为监督目标，而非未经检查的自由文本思维链。

四类多步骤题：扩展欧几里得（Bezout 恒等式与最大公因数）、三模 CRT、三次商/二次除式多项式长除、矩阵逆的左右乘积证书。验证器直接检查原始数学条件，不要求唯一字符串；Bezout 可接受不同合法系数。数据含题面、参数、证书、简明推导、来源、分区。按规范化题目键哈希分区，避免完全相同题目跨集合，尚非域外盲测。
推导文本只是生成的解释；程序验证的是数学证书而非全文或 Lean 证明。四类题是算法化中级课程，并不等于 CMO/IMO 证明能力。

```bash
python -m unittest discover -s tests -p 'test_certificates.py' -v
python -m rhmath_micro.export_certificates
python -m pip install torch==2.9.1 --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r requirements-compare.txt
python -m rhmath_micro.train_certificates --base qwen --out artifacts/qwen-cert
python -m rhmath_micro.train_certificates --base minicpm --out artifacts/minicpm-cert
```
默认 800 训练/200 开发导出；A0003 先用 32 训练/4 开发冒烟，256 生成预算、512 上下文、2e-5 学习率；评估原始底座和 LoRA，核验适配器重载。真实数量与结果看 CI。下一步才是大规模训练、候选搜索、非模板证明与 Lean。
