# 数学假设理解课程、长推理蒸馏与真实偏好学习验收

## 真实模型实验
- [多步骤证明](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48028919904)：65候选，48训练及6开发内核通过，11未通过。六训练领域，原46条短证明回放，94次实际更新，271.324804582秒。多步开发0/6→0/6，语法拒绝6→3，内核失败0→3；旧短证明7/19→7/19。多步生成15.596749→18.782565秒，未提高准确率或速度。权重SHA256 70b9d69711f8d7620fd32a6e655f3a83ba806e089d007059a17c87148bcd2e97，归档16152304297、摘要sha256:b9f4cf4ff5b7377b5522705527f3f5854ec5e1321dfe7a0c5f102a2d2515092a。不提升为默认候选。
- [真实失败证明DPO](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48029756292)：原训练28题独立生成10通过、16内核失败、2语法拒绝；16对双重核验准入，六学科，16次更新108.003824431秒，峰值RSS5220772KiB。旧开发7/19→9/19（新增4、丢失2），旧迁移3/11→4/11（新增2、丢失1），新开发3/7→2/7（丢失1）；合计13/37→15/37，新增6、丢失4。生成时间51.529290400→50.175255552秒，非受控同机加速结论。权重40d92e48eceaea354f8f9a4fd48fa9fb1eed8897ff228f0fc8a873562df5f599，归档16153124943。登记models/proof-v2-dpo.json，保留原V2候选，未独立重载或新题泛化，不能以净增掩盖退化。
- [OpenR1长轨迹首批实际训练](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48029034030)：固定e4e141ec9dea9f8326f4d347be56105859b2bd68，Apache-2.0，4000题扫描1226候选，训练991、开发235。训练长度桶20/165/329/315/160/2；开发8/45/74/66/42/0。排除参考格式1605、无合格轨迹494、来源669、schema6。实际8短+8长16条，20701监督token，224.010950936秒，1032192可训练参数、峰值RSS7442308KiB。4道开发题前后2/4、截断1/4，累计生成305.294293641→317.321662892秒，首题重载一致。权重97c58f82c0ddbc649f8d6158b5e67a18fe6f476e07134b9c7dd923be81dffb32、归档16153419218；登记models/openr1-pilot.json。已真实训练而非仅数据审计，但未证明准确率增益；1226仅上游完整/Math Verify及精确答案初筛，不是逐步证明或全部权重训练，原始题目权利仍需逐项核查。

## 新研发
- [首版数学假设对比审计](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48030920547) 66训练20开发；[第二版真实审计](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48031328232) 96训练24开发6解析迁移，六类训练均16条。题键、题面、pair分组隔离，真假条件与精确证据分别评分；六家族证据由符号运算及枚举复核，三未训练家族解析参考为作者推导，非内核验证。SHA256 train e374b75c91a4a800e884b80cdf773640b524d72a4015ef13f8e0af633b877ed5，dev f5b05fac64a54fe9c9f79f64d309b2ce7e33075424389afa0a17d15932e6fbe8，transfer f1f2620a1efe34fae0b02ba4c9f3c625247ca2dd8a3ea3398ab8ebd212704afc。
- [假设理解纯模型SFT](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48031549431) 96训练、12同家族开发、6未训练家族迁移，1024生成预算，独立生成后评分、成对全对及真假子集统计。前置测试通过，已进入模型流程，未核实权重更新或准确率。
- [固定V2与DPO新题迁移](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48031937428) 排除历次Herald候选ID、陈述与完整导入组合，先独立内核复验再比较两固定权重，不训练或调参。前置任务已启动，尚未确认新目标数量或结果。
- [完整165项基础回归](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48031937567)成功。代码测试不代表数学能力。

## 限制与后续
405B教师 [48023764913](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48023764913)、过程纠错 [48026626203](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48026626203)最后检查仍运行，不推断成绩。现阶段保留V2，优先研究缓解数学能力遗忘、长推导监督的训练量和跨家族理解；继续保留128K上下文与64K输出目标，但实际64K生成、私有资料实际训练、通用中学/大学/研究生难题泛化和Windows16GB运行均未验收。此次新实验为CPU预算下的小规模研发，不是完整模型发布。归档有限保留，不以配置或候选数作为完成成果。
