# 轻量底座与强教师联合研发决策

## 选型结论（2026-12-08）
继续 MiniCPM5-1B 与 Qwen3-0.6B 双底座，优先验证 MiniCPM 的数学潜力而不是宣称已胜出。16GB 系统 RAM 条件下，现有 FP32 CPU LoRA 已测约 4.87/6.61 GiB 进程峰值；不是 Windows 整机保证。原 10M 级 Scratch 作为研究对照。
LoRA 不缩小底座总参数；量化降低权重精度和体积；知识蒸馏将教师行为监督给较小学生，不能保证保留所有教师能力。15B 及更大模型只作为教师候选，不默认在本地微调或加载全精度。
参考：
- [LoRA 原论文](https://arxiv.org/abs/2106.09685)
- [DeepSeek-R1 开源及蒸馏说明](https://github.com/deepseek-ai/DeepSeek-R1)
- [MiniCPM5-1B 官方模型卡](https://huggingface.co/openbmb/MiniCPM5-1B)：专项教师、OPD、JustRL 长度策略。
- [MiniCPM5-15B-A2.5B](https://huggingface.co/openbmb/MiniCPM5-15B-A2.5B) 教师候选。
当前小模型纯证书正确率未提高；混合系统结构化工具 300/300 不代表小模型超越。先做基座保留、数学能力对照与实测，再决定主底座。

## 蒸馏数据规范
1. 教师运行前确定上游模型固定 revision、许可证、输出训练许可及计算预算；不得擅自付费，不复制无权使用的训练题。
2. 固定训练注册表（六类证书，训练键），外部生成记录只提供 key、teacher、revision、license、truncated、output。问题参数从可信训练注册表取，不信任教师输入参数或标准答案。
3. 独立核验证书，只接收数学有效记录；拒绝开发/未知键、重复键、截断、版本不明、未经允许的许可标签与错误证书。许可标签本身不是法律审计。
4. 只用核验证书和由数学条件重建的解释，不直接把教师自由文本标记为正确。以后 Lean 证明独立验证。
5. 比较原底座、程序化监督、教师证书监督、DPO 和混合工具；同题同生成预算，报告神经模型分数和工具分数，冻结域外测试。教师推理消耗独立记录。
目前只完成准入框架和合成测试，不存在真实大型教师数据、蒸馏训练或性能结果。需从实际教师产物获得证书后再启动学生微调；0 条通过时不得训练。

## 文本路由
新增严格中文模板与少量改写模式，不读取金标参数。六类证书支持中文题面入口，基础八类保留原精确解析。歧义、不支持的题面和奇异矩阵拒答；不是一般自然语言理解。
运行：
```bash
python -m unittest discover -s tests -p 'test_routing.py' -v
python -m rhmath_micro.router_eval --out artifacts/router.json
python -m rhmath_micro.teacher_intake --input teacher_outputs.jsonl --out artifacts/distill
```
教师记录示例中的 revision 必须替换为实际 40 位提交哈希，license 需人工核查。输出保留教师元数据和原始文本哈希，不宣称原始自由文本数学正确。后续将准入数据实际接入 SFT，另建跨模板盲测。
