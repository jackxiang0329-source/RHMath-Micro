# 精确工具基线与课程数据

八类模板：分数、方程组、导数、积分、行列式、模逆、组合、递推。求解器只读取题面，不读取答案或键。使用白名单完整匹配和精确有理数，拒绝未知题面、无唯一解及超预算输入，不执行输入字符串。模逆有限枚举、递推闭式、方程组克拉默法则代回、积分端点平均、组合递推乘积，与数据生成路线交叉核验。

```bash
python -m unittest discover -s tests -p 'test_exact_solver.py' -v
python -m rhmath_micro.export_curriculum --part train --per-topic 100 --out artifacts/curriculum/train.jsonl
python -m rhmath_micro.export_curriculum --part dev --per-topic 50 --out artifacts/curriculum/dev.jsonl
```
每条保存来源、分区、答案、解释与验证器；导出打印 SHA256 和核验数。计划 800 训练与 400 开发样本，实际以 CI 为准。解释为受控模板，不是 Lean 证明；工具准确率不能算作纯模型准确率。当前 LoRA 仅答案监督，尚未使用解释训练。后续扩展独立证明集、符号解析、Lean。
