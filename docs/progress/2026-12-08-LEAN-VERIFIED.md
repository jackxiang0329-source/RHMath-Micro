# Lean 4 真实内核核验成功记录

[修复后 Lean CI](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48004615379)，job 147267724249，Lean 4.19.0，commit 6caaee842e94。全部步骤成功，产物已上传。

- 4 个通用引理：common_dvd_combination、bezout_common_dvd、potential_two_edges、sum_bound。原始日志 print axioms 显示仅 propext 与 Quot.sound，均无 sorryAx。
- 六类具体证书各 5 题，30 个闭合算术命题均通过 Lean decide 内核检查。图结构、题面理解和一般定理完整形式化仍不属于此结果。
- 故意错误的命题 2+2=5 被 decide 拒绝，CI 负例测试成功。
- 初次编译失败原因与修复见 [先前记录](2026-12-08-LEAN-TRANSFER.md)，未隐瞒失败。
- [迁移开发题基础 CI](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48004487483) 35 项测试全部通过，24 道非模板开发题答案已复核；尚未进行三模型迁移评测，当前工作流手动触发以控制并发。
- [三底座试采样](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48003554984) Qwen 和 MiniCPM 完成，均 0/6；R1 仍运行。未经教师数据质量门槛和许可审核不得启动学生训练。

后续：检查 R1 真正采样通过数、评估其长推理预算影响；使用非模板评测比较底座，不能将上述 Lean 工具通过率作为模型准确率。继续证明型数据、完整通用定理形式化、模型输出受控翻译及量化部署。
