# 图论、可验证奖励与候选搜索接续

## 已验证
- [候选搜索基础 CI](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48000768184)：16 项测试通过，包括预算、拒答与参考答案隔离。
- [图论奖励数据 CI](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48001238213)：3 项独立测试通过，构造与验证器独立对照 Bellman-Ford 和穷举割；导出成功。
- 图论训练 300、开发 100 条。训练偏好 900、开发偏好 300 对（含四类代数证书重新采样，不能全部计为新独立题）。
- train-graphs SHA256 f793c5223aae062d2fc1a128aca099a46f65b79a5785a891a99394a49691cd4b
- dev-graphs SHA256 a2687ae825fb40cee35815e08801f99a52d879906fa173fb80ee0f19b350328f
- train-preferences SHA256 88b5d727cb72cc4cbb91e2af0be30b29192faf577cec79413f3d81f854e2a272
- dev-preferences SHA256 d7638dfbb1b05eb42b76b6750cd45c669d65d46cc3cce11e7c3f4eac90536fef
- 校验和来自真实日志，未独立下载重算。累计 2600 条已导出基础、代数证书与图论课程记录；不是竞赛盲测。

## 在途
- [A0003](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48000559716) 两底座运行中，暂未确认数学成绩。
- 新增证书搜索工作流：同仓库 main 成功训练后自动触发，核查来源 run 和适配器 SHA256，再以每题最多两候选、每候选 256 token 的预算进行真实验证搜索；也可手动填写成功训练 run ID。
- 工作流仅允许读权限，不提交权重、不访问秘密，使用 safetensors。搜索只验证证书，不验证完整自由文本证明，仍为开发集。新增工作流尚未验证实际成功触发。
- 合成偏好对尚未用于 DPO、GRPO 或 JustRL II，不能称为完成强化学习。

## 后续
先完成 A0003 与搜索实测审计；若仍为零，修正模板、生成预算及监督目标并重新评估。然后将偏好对用于小规模受控训练，分别报告贪心、搜索、奖励训练结果；建设域外证明盲测和低内存部署。
