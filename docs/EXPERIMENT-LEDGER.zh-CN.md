# 实验账本

## 2026-12-08 Scratch-S0001（已验证）
- [Actions #1](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/47997503306)，提交 774c27e9586d9f17a9247e91feb3fc2952dc7b81。
- CPU PyTorch 2.6.0，seed 42，103488 参数；512 训练样本，30 步，累计抽样 480；64 验证与 64 测试样本。
- 训练首末 loss：3.0438528061 → 2.4659433365；验证 loss：3.0375476986 → 2.4862632887；测试 loss：2.4847764857。
- 验证与测试准确率均 0/64；4 项测试全部通过。
- 训练循环 0.190357 秒；Linux peak RSS 367276 KiB；模型文件 421378 字节。
- 权重 SHA256：e033d68a919d9054a1c6b6b653a64f86c6a00b60519da246baad133ff3c37bd2。
- [产物](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/47997503306/artifacts/16138139848)，日志已核查，未独立下载重算权重 SHA。
- 结论：训练链路成立，模型能力尚未形成。

## 2026-12-08 Adapt-A0001（已验证）
- [Actions](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/47998255928)，提交 b68c3f11025c32cd569e5b1594a771a2ecbfe052；job 147246816713 全部成功，6 项测试通过。
- Qwen/Qwen3-0.6B，revision c1899de289a04d12100db370d81485cdf75e47ca，seed 42，FP32 CPU LoRA rank 8；597196800 总参数，1146880 可训练参数，8 步。
- losses: 2.8389256001,1.7052766085,2.8937742710,1.5964292288,1.1509186029,1.5249136686,2.2061195374,0.9862517715。
- 严格格式 dev：0/8 → 1/8；原评分规则要求答案标记，漏计多项正确数学表达。人工日志审计发现底座有正确末尾结果 -17/9 与 -11，微调也有这两项；因此不得将格式提升称为数学能力提升。样本严重偏向分数（5/8），无积分；非盲测。
- 训练循环 11.814367654 秒，Linux peak RSS 4877056 KiB（4.65 GiB）；不等于 Windows 总内存。适配器 4602248 字节，重载结果完全一致。
- SHA256: 58f641c34fba69f8ac602c55e6781549362fc896b33f3b7f27e9130a33a42f8f。原始日志已审计；权重未独立下载重算 SHA。
- 下一轮：平衡 8 类开发题，分离数学正确率/格式正确率，Qwen 和 MiniCPM5 同预算对照。详见 COMPARE.zh-CN.md，结果待 CI 核验。
