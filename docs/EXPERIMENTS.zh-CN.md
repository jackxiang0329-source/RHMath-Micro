# 实验协议

## 环境
Python 3.11；CPU 版 PyTorch。Windows PowerShell 可执行：
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt --index-url https://download.pytorch.org/whl/cpu
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m rhmath_micro.train --smoke
.\.venv\Scripts\python.exe -m rhmath_micro.train --steps 1000 --threads 4
```
默认约千万参数，32 字符上下文；冒烟配置约十万参数。初期只验证训练路径与基础运算，非竞赛能力。
输出 artifacts/model.pt 与 metrics.json；CI 作为有期限的 Actions artifact 保存，不将二进制权重直接塞入 Git。
按规范化问题键哈希分区，避免相同键跨分区；仍存在模板同质性，需额外域外评测。
测试固定种子与样本，不用于选择模型；实际研发需另建冻结的盲测集。
纯模型贪心精确匹配；报告未终止答案为错误。未来对 DeepSeek 的比较需锁定版本、提示、工具权限、预算、题目与评分协议。
中文自然语言分词、长上下文、符号工具、Lean、课程数据均未实现。
