# 有界 Lean 搜索与神经策略排序

[真实 Lean 搜索 CI](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48005383144) 成功。12 个预定义一般性整数、自然数及列表命题，12/12 通过 Lean 内核，合计 43 次策略尝试；使用固定白名单，非神经模型生成证明。前轮 4 个引理与 30 个闭合命题属于不同核验任务，合计 46 项成功核验记录，不宣称 46 个独立新数学定理。 [基础 CI](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48005383032) 37 项测试全部成功。

下一实验使用 Qwen3-0.6B 对固定策略逐项计算条件对数概率，比较固定顺序与模型排序各最多三次内核调用。记录模型排名成本、总输入 token、两种策略各自通过率、尝试次数与内核耗时；即使排序减少次数，也须考虑模型计算开销。纯符号 12/12 是十次预算结果，不与三次预算混淆。工作流改为自身修改或手动触发，不会随普通提交重复运行；25 分钟上限。模型排名尚未取得实测结果。

[三底座非模板数学迁移评测](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48005194781) 已触发，12 道/模型，512 新 token，最多两模型并行。 [R1 教师采样](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48003554984) 记录时仍运行，未确认合格数据，学生训练继续暂停。无额外付费 API 或 15B 教师运行。