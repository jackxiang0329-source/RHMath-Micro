# 实验账本

## 2026-12-08 Scratch-S0001（已验证）
- [GitHub Actions #1](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/47997503306)，提交 774c27e9586d9f17a9247e91feb3fc2952dc7b81。
- CPU PyTorch 2.6.0，seed 42，103488 参数；512 训练样本，30 步，累计抽样 480；64 验证与 64 测试样本。
- 训练首末 loss：3.0438528061 → 2.4659433365；验证 loss：3.0375476986 → 2.4862632887；测试 loss：2.4847764857。
- 验证与测试准确率均 0/64，不能声称获得数学能力；4 项测试全部通过。
- 日志记录训练循环 0.190357 秒（不含加载、评测）；Linux peak RSS 367276 KiB；模型文件 421378 字节。
- 权重 SHA256：e033d68a919d9054a1c6b6b653a64f86c6a00b60519da246baad133ff3c37bd2。
- [产物 16138139848](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/47997503306/artifacts/16138139848)，有保留期限；日志已核查，未独立下载重算权重 SHA。
- 结论：训练链路成立，模型能力尚未形成。后续主要路线改为合规开源底座微调。
