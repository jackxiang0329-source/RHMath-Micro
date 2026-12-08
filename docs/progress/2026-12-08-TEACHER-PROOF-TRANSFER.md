# 证明模型真实收益、外部大学数学与开放强教师蒸馏

## 实测完成
[Herald形式证明LoRA](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48020461263)：46条内核验证训练全部适配上下文，七学科、92次更新、281.645375963秒，1146880可训练参数，峰值RSS5176836 KiB。19道隔离开发题，原始0/19（19拒绝），微调4/19（2条参考策略完全一致，3语法拒绝、12内核失败），生成190→214 token、43.160522375→47.637556488秒，离线验证19.910959156秒；首题重载一致。权重4602248字节、SHA256 52b26ca59a1b3769d69cddffbe19c86c48cc6418f32f3edf8f79522a25ab71a3，归档16150890117、SHA256 a903ca28e064398c320b9ea22f772c930eecf439a0c9300d1b4063e8ae359db3。真实纯模型短策略生成的正向结果，包含格式学习；不证明自然语言通用证明能力或真正独立盲测。
[UGMathBench外部大学数学](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48020080266)：6个文件1886组、71组合规（抽象代数0），5学科各取1组共15变体。BF16 CPU、256新token、无工具。
|模型|正确|全三变体正确|截断|生成秒|峰值RSS KiB|
|---|---:|---:|---:|---:|---:|
|Qwen3-0.6B|2/15|0/5|9|307.11754872|2387760|
|Qwen2.5-Math-1.5B|0/15|0/5|15|627.207686958|4142700|
不是全量UGMathBench官方分数，1.5B全部截断，不能判定真实数学能力更低。两底座均离目标甚远。
[完整基础CI](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48022779145)142/142通过（包含本轮两项强教师过滤测试及两项TeX测试），最新下载修复后的CI仍运行。

## 实际开发与在途
- 405B开放教师 OpenMathInstruct-2，数据卡CC BY 4.0，固定版本审计、原MATH训练来源、完整推导末尾有理数与参考一致、精确题面去重/分组及UGMathBench六文件所有变体哈希排除；最多256训练，至少96完整上下文才训练，不以最终答案一致证明每步正确。[首次失败](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48022015392) 数据接口拒绝网页历史revision，未读语料或训练。改为先用官方API解析提交和许可，再锁定真实revision并记录，[复测](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48023007141)尚未确认下载或训练完成。首次成功后固定实际revision；不静默回退。
- [固定证明权重新模块迁移](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48022505695)已进入真实流程，最多14条新内核目标，排除原65条通过记录的ID、陈述及完整导入组合；无需重训，尚未核实结果。共享单个模块与语义近似污染仍可能存在。
- [1.5B分步推理训练](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48020714680)仍运行，未核实结果。
- 实际盘点账户24仓库、8个数学仓库文件树，7私有、1公开竞赛库许可NOASSERTION；私有LaTeX样本识别到exercise/solution格式，其他模板不一致。新增本地TeX候选抽取、审核哈希、非Git目录导出、兼容现有local_sft训练；不复制私有名称/路径/原文到公开仓库。实际私有数据尚未准入或训练，原题版权、宏依赖、近似评测污染须人工审核。

## 研发判断
保留已经取得收益的规划与形式证明权重，优先扩大真正多样、完整的教师数学推导及验证证明；不再通过增加基础题模板或符号工具数量声称模型自身能力提升。当前形式证明有初步收益，通用纯模型数学仍低，尚未完成研究生自然语言证明、独立盲测或Windows16GB端到端验证。