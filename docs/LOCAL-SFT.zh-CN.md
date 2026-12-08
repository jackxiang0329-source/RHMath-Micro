# 自有数学仓库的本地权重训练
不只检索：从用户授权的本地 Git 固定提交中提取明确审阅的 JSON 题目/解答对，直接监督 Qwen3-0.6B LoRA。每条记录指定 root、revision、path、pointer、question_field、solution_field、reviewed_sha256、rights_reviewed=true、math_reviewed=true、partition=train。reviewed_sha256 为 JSON [题目,解答] UTF-8（ensure_ascii=False、separators=(",",":")）的 SHA256。精确排除已登记规划/迁移及纯推理开发题，禁止评测路径、符号链接及未审阅材料；仍需人工排除同题改写和第三方版权问题。人工审核声明不是机器证明。
所有清单、导出、训练产物只允许 ~/.rhmath-micro 下非Git路径，模型加载 local_files_only=True，不上传、不调用外部API，不打印私有原文。训练CPU FP32、rank8、1024上下文，不截断解答，最多512次更新。尚未执行真实私有数据训练；CI仅检查合成Git夹具，不能把入口实现视为已有私有模型成果。
```bash
python -m rhmath_micro.local_sft build --manifest ~/.rhmath-micro/approved.json --out ~/.rhmath-micro/private-train.jsonl
python -m rhmath_micro.local_sft train --corpus ~/.rhmath-micro/private-train.jsonl --sha256 <导出摘要> --out ~/.rhmath-micro/private-adapter --steps 128
```
需要本地缓存固定Qwen权重及现有CPU依赖。不得将私有模型和语料上传公开仓库。后续优先建立独立私有评测清单并在相同题上对照基础模型，未评测不宣称能力提升。

## 有界训练会话与阶段热启动
最新训练命令、内存/磁盘门槛、阶段目录与父权重清单见 [本地持续训练规范](LOCAL-TRAINING.zh-CN.md)。原输出路径下改为 stage-NNNN/adapter 与阶段 metrics.json，顶层 metrics.json 记录最后已保存阶段。默认30分钟软限时，资源不足保留已有阶段；不保证一步内部不超限。私有权重尚无独立能力验证，热启动不是完整恢复。
