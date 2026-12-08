# 语义规划专项训练、外部证明分解与教材记号
## 已完成实测
- [原始 Qwen 语义规划基线](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48013017633)：12 正例，精确计划1、候选正确1、可执行候选3；4负例错误候选2，截断1，共626生成token，累计120.054828117秒，峰值RSS 5072196 KiB。不是通用数学能力成绩。
- 96条原创专项计划训练样例（72正例、24拒答），训练题面与非拒答计划精确去重、与开发清单精确隔离，正例经工具检查。生成数据测试通过（完整基础CI [101项](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48013857628)）。训练/开发数学结构相似，非严格域外盲测。
- [一般有理不等式](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48014247461)：新增完整实解集运算，原分母定义域、代数实根隔离、奇偶重数与区间符号证书；专项53项、[完整108项](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48014247404)通过。课程操作累计36类（不把输入适配单独算作运算）。
- [教材数学记号完整CI](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48014440137)：111/111通过（含3个记号适配测试）；[课程回归](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48014440260)53/53、参考题41/41、拒答15/15。增加结构化表达式中的受限LaTeX分数、上标与隐式乘法。旧三个开发评测的热进程P50分别1.579518、1.702759、1.006431 ms，P95分别59.159038、29.158684、61.263733 ms；相比上轮有所增加，未证明提速。仅符号工具与受控路由，非冷启动/神经/Windows端到端。
## 已提交并正在真实运行
- [96条计划LoRA](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48013857588)：已进入训练及同集评测流程；本记录写入时未结束，未确认训练完成、权重、正确率提升或训练耗时。训练前后同一开发集及生成预算，模型结果始终标记待核验候选。
- [外部证明目标分解及诊断](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48013991636)：已进入Mathlib真实求解流程，仍运行。保留原0/12基线，新增正控制、目标分解、定理搜索与逐题诊断；不能将运行中视为证明成功。
## 限制
不宣称通用神经模型本体已提升，不把公开开发题计为盲测，不把数学工具核验等同原题语义核验。未实际训练新外部语料或建立用户真实私有全库索引，未完成Windows 16GB端到端实测；LaTeX适配目前针对结构化字段，不是全文数学文档、图片识别。后续优先审核两项在途实验并依据真实失败改进，推进独立复杂题与合规知识增强。