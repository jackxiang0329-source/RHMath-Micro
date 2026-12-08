# 可验证证书 DPO 实验 A0004

A0003 证书监督在两底座均 0/4。A0004 改为同结构正确/错误证书的离线直接偏好优化，不使用 A0003 适配器，避免继承已知负面结果。六类包括四类代数/数论和两类图论最优性。

标准 DPO 目标为负 log sigmoid(beta * [(log pi(y+) - log pi(y-)) - (log ref(y+) - log ref(y-))])。参考为冻结原始底座，预先计算序列 completion-only 对数概率（含 EOS），训练时不常驻第二份权重。使用确定性 eval 模式禁用 dropout，先无梯度算 DPO 斜率，再分别重算正/负 completion 反传，降低峰值内存；单元测试检验梯度方向。不是在线 RL，不称为 GRPO 或 JustRL II。

困难负例与正确证书具有相同结构，优先字符长度接近，并经过数学验证确认无效；不把其他合法证书误作负例。仍可能存在表面特征偏差。默认 12 训练对、6 开发对、beta=0.1、lr=1e-5、rank=8、上下文 768、生成 192，固定基座 revision。首轮仅技术试验，不能推断统计显著性。
单独报告配对偏好准确率和实际生成证书通过率、截断、耗时、内存；偏好分数改善不等于数学解题正确率改善。开发集非盲测。权重重载验证的是配对分数，不是完整生成一致性。

```bash
python -m pip install torch==2.9.1 --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r requirements-compare.txt
python -m unittest discover -s tests -v
python -m rhmath_micro.dpo --base qwen --out artifacts/dpo-qwen
python -m rhmath_micro.dpo --base minicpm --out artifacts/dpo-minicpm
```
工作流每模型限 35 分钟；未实测不宣称成绩。下一阶段用更大开发集、自然语言和域外证明测试，评估生成预算影响，继续数学工具辅助与形式化验证。
