# 长轨迹真实语料准入与Proof-V2重载

## 本轮已核实
[OpenR1数据审计](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48028321856)：真实版本e4e141ec9dea9f8326f4d347be56105859b2bd68，Apache-2.0，default/train，MiniCPM5-1B固定tokenizer。1000题实际读取，304初筛通过，训练分组242、开发62，按学生监督token桶：
|长度|训练|开发|
|---|---:|---:|
|256～1023|4|3|
|1024～2047|37|10|
|2048～4095|73|23|
|4096～8191|84|18|
|8192～16383|43|8|
|16384～32768|1|0|
排除参考格式398、无完整正确有理数轨迹125、来源173；5671已知评测题哈希排除。来源计数aops_forum42、olympiads258、number_theory1、olympiads_ref1、inequalities2。初筛依据上游完整和Math Verify标签、精确末尾值及长度，不代表每步证明正确或题目版权逐条通过。短训练桶4<8，训练门槛不通过，未更新权重。上轮失败[48027465092](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48027465092)为eligible字段重名，未输出报告。已修复、加回归测试，固定实际版本并扩大4000题扫描 [48029034030](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48029034030)，记录时前置安装中，未确认新准入和训练。

[Proof-V2独立重载](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48028516748) BF16 job147347207818 成功，权重SHA256 613bf029d8a5b8d103c5465bac13bb3302b025da63f7d4d3c35623fad2976e13，重新构造冻结37题，核对训练ID与原日志题序。旧19题7、旧11题3、新7题3，合计13/37；生成文本35/37一致、内核状态37/37一致，无成功丢失或新增。生成22.285041146+13.308201471+8.823851306=44.417093923秒，核验18.843022533+11.744118478+6.383664588=36.970805599秒，加载13.977502081秒，峰值RSS2649092KiB。BF16底座+PEFT默认适配器精度，不是INT4；独立FP32仍运行，不能以训练进程70.54秒直接认定精度加速比。不是新题泛化、不是Windows性能。模型清单已登记真实BF16结果。

## 新增多步形式证明训练
[真实多策略证明任务](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48028919904)，使用真实Herald中2～12行完整受限策略、排除原训练/评测候选ID及原评测模块组合，按组隔离并逐条内核复验；至少16新训练、4领域、5开发才开始从Proof-V2继续训练，回放原46条短策略训练题，保留旧19道开发集回归。模型先独立生成再离线Lean核验，无工具反馈。不将受限多行形式证明说成自然语言完整研究生数学能力，不将2～12行称为64K长轨迹。前置测试已过、尚未核实真实候选/准入/训练结果。

## 质量与在途
[完整155项基础CI](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48028919896)成功，长轨迹修复后的152及重载模块153也已核实。最新版4000题配置回归 [48029033955](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48029033955)仍运行。[405B教师蒸馏](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48023764913)、[过程纠错](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48026626203)仍运行，未核实收益。真实私有仓库训练、64K生成、128K有效理解、Windows16GB性能及通用研究生自然语言推理均尚未验证。下一步按真实训练与独立准确率决定权重，不以测试数代替模型数学能力。
