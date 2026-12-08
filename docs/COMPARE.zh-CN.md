# 统一底座对照实验 V2

MiniCPM5-1B 官方模型卡确认标准 LlamaForCausalLM、1080632832 参数、Apache-2.0、Think/No Think 模板。[固定上游版本](https://huggingface.co/openbmb/MiniCPM5-1B/tree/2a83ad0b2f304bdb1402b5433bd3e113df249d8a)。Qwen 沿用 A0001 权重版本。共同环境采用 Transformers 5.6.2、PEFT 0.19.0；依赖组合需由 CI 验证，完整 pip freeze 记录在日志。

每个模型使用相同 8 类题：分数、方程组、导数、积分、行列式、模逆、组合数、递推数列。每类 2 道训练、1 道开发。每题只更新一次，默认关闭思考，256 token 训练上限，64 token 生成上限。小样本只验证工程链路，不代表统计显著结果；更长思考模式独立报告。
数学正确率与严格格式率分开；保守接受末尾数字、分数、LaTeX 分数和 boxed、成对变量，截断结果单独计为失败。仍存在提取歧义，不用于证明评分。旧 A0001 严格格式率不可直接当数学正确率。

```bash
python -m pip install -r requirements.txt --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r requirements-compare.txt
python -m unittest discover -s tests -v
python -m rhmath_micro.compare --base qwen --out artifacts/qwen
python -m rhmath_micro.compare --base minicpm --out artifacts/minicpm
```
分别记录实际版本、生成 token、评测耗时、训练损失、峰值内存、适配器校验和与重载一致性。工作流仅文件变更时自动启动，或手动启动；每模型最多 30 分钟。不自动执行大量训练。
