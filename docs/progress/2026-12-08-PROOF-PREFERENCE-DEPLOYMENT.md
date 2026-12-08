# 模型本体：真实证明错误偏好与精度重载验收

## 完成的真实权重精度对照
[独立重载任务48028516748](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48028516748) 两组均成功。同一V2权重SHA256 613bf029d8a5b8d103c5465bac13bb3302b025da63f7d4d3c35623fad2976e13，固定37题与源数据/训练ID核对，无重训。
|指标|FP32|BF16|
|---|---:|---:|
|旧开发|7/19|7/19|
|旧迁移|3/11|3/11|
|新开发|3/7|3/7|
|文本复现|37/37|35/37|
|内核状态复现|37/37|37/37|
|生成token|250|247|
|累计生成秒|68.030458522|44.417093923|
|累计核验秒|50.953297651|36.970805599|
|载入秒|7.115169910|13.977502081|
|峰值RSS KiB|5124624|2649092|

观察到生成时间降低34.71%、峰值RSS降低48.31%，未丢失原正确题。独立托管Linux CPU任务、两线程、软件和输入一致，但硬件与负载可能不同，不是受控同机基准或端到端加速保证。BF16是证明专项实验部署候选，不等于量化到INT4。原FP32日志scope误写BF16，已改成实际dtype；记录中的独立dtype及实际加载参数未受影响。已写入models/proof-v2.json，模型归档有限保留期，不是永久发布。

## 本轮新开发
- [真实失败偏好训练](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48029756292)：从V2实际156训练ID中每领域最多4题，最多28，隔离37个历史评测目标的ID/陈述/完整模块。模型独立生成后筛选语法合规、未截断而内核未通过的候选，再核验参考和失败候选，至少8对4领域才以V2为冻结参考进行DPO更新。失败证明不代表命题为假；训练pair margin不代表泛化。真实任务已进入模型流程，尚未验收准入、训练或成绩。
- 长推理入口新增general/proof/rational三种任务（自定义默认general，原两题数值评测不变），避免证明题强制输出数值；本地适配器清单严格比对固定底座、权重哈希、safetensors和PEFT配置；可选1～16线程、逐token软截止和停止原因。哈希不认证能力，软截止不是模型加载/预填充硬超时；此次新权重长推理入口尚未实测，64K实际生成未验收。
- [完整159项基础CI](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48029939668)成功，前一提交157项通过。

## 尚未验收
[405B强教师](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48023764913)、[过程纠错](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48026626203)、[OpenR1四千题](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48029034030)、[多策略证明](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48028919904)最后一次检查均运行中，不推断其准入、权重或成绩。继续以模型自身知识内化、数值推理、长链证明与实际性能为优先，数学工具仅用于辅助及独立核验。真实私有训练、通用中学/本科/研究生高难题独立泛化、Windows16GB、64K生成仍未达标或未验证。
