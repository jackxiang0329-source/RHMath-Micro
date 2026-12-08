# 本科及博士数学外部证明评测资源

## MA-ProofBench
[OpenBMB MA-ProofBench](https://github.com/OpenBMB/MA-ProofBench) 固定提交 31bab4c78fd1b0c464e767d62e9202163d1e9029，数据文件 benchmark/ma_proofbench.jsonl，Git blob 0d8d3caf85923a72722c379e7f6635084f0814cc，173727 字节。已通过公开仓库读取确认 200 条 JSONL，字段 id、split、informal_statement、formal_statement、header、topic、tag、version。上游 MIT 许可证，仍需分别审查原始教材/试卷权利。上游文档说明本科和博士题各100，六大主题，Lean 4.28.0；本项目 core/Mathlib 4.19.0 不与其直接兼容。不能直接把数据中的 header 当代码执行。
新增固定版本下载、Git blob 校验、分层数量、主题及版本统计的公开 CI；只输出元数据及 SHA256，不复制题目或证明，不作训练或知识索引。当前仅审计，不是模型证明成绩。未来以独立 Lean 4.28 环境、审核后的可信题面及证明检查执行外部评测，统一预算、记录拒答与失败。公开题不能视为秘密盲测。

## ProofNet-Verified
[ProofNet-Verified](https://github.com/marcusm117/ProofNet-Verified) 固定提交 57c4e00534b242138713909050dcaf2162e34c4b，Apache-2.0 上游项目；上游说明 367 个修订证明问题，最新环境 Lean 4.34.0，亦提供 4.28 存档。原始 ProofNet 存在形式化与自然题意不忠实的问题；优先审计修订数据，避免把形式化通过等同于原题正确。尚未下载训练或运行证明。所有上述外部评测与训练、RAG 严格隔离。