# 纯模型推理监督实测、开放证明准入与数学专用底座

## 已完成真实模型实验
[128条纯推理监督对照](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48017183777) 两组均成功，固定Qwen3-0.6B revision c1899de289a04d12100db370d81485cdf75e47ca，同训练/开发SHA256 34810700699edee3db82579fac877c0454ca0bb90ac73e9bfd57f9f1afbdd6be / 79cd88e9aae0716a274d47a0e59ac5b52c85b5da2ef5d6739ce6578f4eeec5ef。八领域、128训练/16参数区间迁移开发，推理无工具。
|指标|仅答案监督|分步推导监督|
|---|---:|---:|
|基座→微调严格正确|0/16→0/16|0/16→0/16|
|基座→微调格式|0→16|0→14|
|基座→微调截断|13→0|13→1|
|监督token|862|8941|
|训练秒|226.973058829|362.142863107|
|基座→微调生成token|2767→114|2767→1444|
|基座→微调生成秒|358.901534553→23.356610965|389.139930909→208.633836144|
|峰值RSS KiB|5154716|5132644|
仅答案adapter SHA256 38941efdf1c91ea8688557ccb1e9d522fbb3db89eea949694c5cfad190cbe955；分步adapter 577d233089154ae2c6fbadb9b6e09dcc6f04996964a4bcf73b96ad92a8ae4814。均4602248字节，首题重载一致。两组均未改善严格数学答案成绩，不能以格式或速度代替正确率；未对生成全文人工复核，不能断言每题中间推导全错。训练语料小且家族有限，不把本轮失败外推成所有监督学习无效。

[三底座纯模型同题比较](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48019340465)，BF16 CPU、256token、8题，样本SHA256 5a17b38409e5d08b7980e2c44c6cc3c94549cdbe8e13aff78608ba58f9ec3465。
|底座|严格/宽松正确|截断|生成秒|峰值RSS KiB|
|---|---:|---:|---:|---:|
|Qwen3-0.6B|0/8、0/8|5|91.163724302|2207668|
|MiniCPM5-1B|0/8、0/8|7|249.690145834|2548648|
|Qwen2.5-Math-1.5B-Instruct|0/8、0/8|8|253.890151361|4182996|
大比例截断，不能据此定最终底座；BF16真实可运行，非Windows实测。数学专用底座固定ed26cc9ed72a89baf46a5fa98a1fdba10862ba75，Apache-2.0。

## 已实际准入开放形式证明
[第一次复验](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48018964537)选中0；保留失败记录。第二版支持受限声明上下文并统计过滤原因，[真实复验](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48019597385)从44553条中选77，65条内核通过、12条失败；46训练、19开发，7学科。训练分析8、测度8、拓扑7、代数8、线代3、概率8、数论4；开发分析3、测度3、拓扑2、代数3、线代2、概率3、数论3。固定Mathlib4.11.0 commit 20c73142afa995ac9c8fb80a9bb585a55ca38308。正式准入仅受限形式证明，不是自然语言证明认证。原定理可能已存在于库。固定归档16148084703，摘要sha256:a416096659ad481b2e47806692652e4e995d90eb34b1163490e72716008f84ee。
[正式证明LoRA](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48020461263)已通过产物下载与前置环境检查，进入真实模型流程；记录时未核实训练完成或结果。两轮最多92更新，19题离线Lean验证，不用Lean指导生成。

## 本轮其他在途实验
- [UGMathBench](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48020080266)：6学科固定数据LFS校验，选择单有理数三变体组，Qwen3-0.6B及Qwen2.5-Math-1.5B，均已进入模型评测；记录时未完成。不使用评测数据训练，非官方全量成绩。
- [数学专用1.5B低学习率分步推理微调](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48020714680)：128训练，8同域参数迁移，512新token，BF16 CPU，lr5e-5，已启动；记录时正在安装/前置检查，未核实训练开始或完成。
- [已核实完整138项测试](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48020460945)，最后1.5B训练配置提交后的[新全量测试](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48020714781)尚在执行。

## 优先级与限制
后续优先审核真实训练结果、分析推导错误与终止预算、增加异质高质量数学题解及已核验形式证明，保持训练和独立外部评测隔离。当前0.6B纯模型未证明有准确率增益，通用研究生难题能力仍不达标；不把工具规划成绩当纯模型正确率。未实际训练私有自有仓库、未完成自然语言证明逐题审阅、未使用付费GPU/API、未验证Windows16GB端到端，不宣称超越大型模型。