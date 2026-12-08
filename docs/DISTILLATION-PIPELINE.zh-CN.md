# 教师-学生蒸馏流水线

三底座对照和 R1 小型教师试采样：[官方 R1 固定版本](https://huggingface.co/deepseek-ai/DeepSeek-R1-Distill-Qwen-1.5B/tree/5d855994a14ece09d6ab1f392b84426484b99da4)。现有 Qwen/MiniCPM 保留，R1 为预蒸馏对照兼试采样代理，不将 1.5B 称为大型教师，也没有宣称实际运行 15B 教师。
```bash
python -m rhmath_micro.distill_probe --base r1 --teacher-per-topic 1 --out artifacts/teacher
python -m rhmath_micro.distill_student --base minicpm --teacher-raw artifacts/teacher/teacher-raw.jsonl --registry-per-topic 1 --rights-reviewed --out artifacts/student
```
rights-reviewed 仅由确已人工核查模型许可和输出使用权的操作者启用，不是自动法律核验。学生从原始教师输出重新独立核验证书，至少六条、覆盖四类，否则跳过训练（即使零样本也写真实报告），不下载学生模型。不得用夹具冒充教师输出。监督内容是验证后的证书及重建说明，不是完整教师思维轨迹。
学生使用原始底座、低秩适配器、低学习率、同预算前后对照，保存真实指标及重载核验；默认不自动触发大规模蒸馏。第一轮六条门槛仅用于技术试验，扩大训练需要更丰富且审计过的教师语料及独立评测。未核实实际教师/学生结果前不得宣称蒸馏已成功。
