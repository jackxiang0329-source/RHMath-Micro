# OpenR1 长数学推导语料与首批长轨迹训练
上游 Hugging Face OpenR1-Math-220k (https://huggingface.co/datasets/open-r1/OpenR1-Math-220k)，Apache-2.0，基于 NuminaMath 1.5、DeepSeek R1 生成轨迹；default数据卡93733行，原生成上限16K。引用数据卡与上游来源，不复制公开题文/推导。先官方API解析实际40位revision、许可，再固定一次读取default/train，最多1000题。仅保留is_reasoning_complete与correctness_math_verify均真、结束原因正常、末尾有理数与参考完全一致的完整轨迹；不采用仅LLM judge通过，不截断，拒绝特殊控制符，去掉单一思考边界但保留数学文本。每题最多一条最短合格轨迹，按学生MiniCPM5-1B实际tokenizer长度分层256～1K、1K～2K、2K～4K、4K～8K、8K～16K、16K～32K；16K以上可能源于tokenizer差异，不代表上游预算增加。排除source明确为test/eval/AIME/AMC、UGMathBench六文件题面哈希、现有原创开发题；仅精确去重，无法排除所有公开预训练/改写污染，来源许可及第三方题目权利未逐项确认，实验不作正式公开发布。若短桶8、1K～2K桶8、两个桶开发各2，才以MiniCPM BF16 rank8、梯度检查点、2304上下文进行16次实际更新，推理预算2048，纯模型同题前后对照；2K以上只统计不训练。真实效果和内存以CI为准，不把16次试验视为64K训练完成；不将教师答案一致视为全部步骤数学正确。产物仅元数据、统计、实验权重和哈希，不发布题解原文。后续依据实际分桶和内存逐步扩大4K/8K，最终128K窗口与64K生成目标仍需真测。

边界修复：显式开启的think标记必须闭合；开发题在选择阶段检查提示长度，避免加载模型后才发现超预算。原始数据的上游正确性仍不等同逐步推导正确。


第二次真实任务 [48027465092](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48027465092) 已进入数据读取及选择流程，但报告构造因eligible重名抛出TypeError，未持久化筛选数、未训练。修复为eligible计数与training_eligible门槛布尔值分离，添加报告构造及隐私字段回归测试，并在开始时记录真实提交版本。重跑前不声称数据准入数。


第三次实际运行 [48028321856](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48028321856) 成功：冻结e4e141ec9dea9f8326f4d347be56105859b2bd68，1000题304初筛合格，训练242、开发62；训练各长度桶4/37/73/84/43/1，开发3/10/23/18/8/0。398参考格式拒绝、125无完整合格轨迹、173来源排除。短训练桶仅4，training_eligible=false，未权重更新。第四版固定真实revision、扩大4000题扫描，保留8+8训练及2+2开发门槛、相同数学检查。尚未确认扩大扫描后训练或收益。
