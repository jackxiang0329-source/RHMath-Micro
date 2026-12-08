# 非模板数学迁移开发评测

新增 24 道独立编制的非课程模板问题，六个主题各四道：数论、组合、代数、线性代数、概率、分析。部分题是常见数学构造，不能排除上游底座预训练见过相似题。绝不将本文件作为训练数据，也不称为秘密盲测或原创竞赛级难题集。
评分仅核验精确整数/有理数末行，截断失败单列；不因自由文本推导表面流畅给予证明分。答案用独立穷举、代数关系或解析公式复核。单元测试实测通过后方可执行模型评测。

三底座统一题面和生成 token 预算，各取每主题前两题（12 道）作首轮，允许单独评测较长思考预算。当前工作流仅手动触发，避免与在途三模型任务重复占用资源。运行：
```bash
python -m unittest discover -s tests -p 'test_transfer_benchmark.py' -v
python -m rhmath_micro.transfer_benchmark --questions-only
python -m rhmath_micro.transfer_eval --base minicpm --out artifacts/transfer.json
```
尚未实际运行模型迁移评测；结果不得用工具替代。后续增加证明题人工评分、冻结外部盲测及同预算 DeepSeek 比较。
