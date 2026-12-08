# RHMath-Micro 免费 GPU 多平台协作规范（2026-12-08）

用户确认采用 Kaggle/Colab GPU 为候选主力公开数学训练平台，GitHub 为统一研发、测试与有界实验中心，单台 Windows 16GB 为私有资料训练、硬件实测及最终量化部署平台。保持纯模型数学理解、知识内化、长证明与快速准确独立解题为最高优先级。

- [Kaggle Notebooks 官方说明](https://www.kaggle.com/docs/notebooks)：用户手动选择 Accelerator GPU，配额与供应以账号界面为准。
- [Colab 官方 FAQ](https://research.google.com/colaboratory/faq.html)：免费资源、闲置超时、运行时寿命及 GPU 类型动态变化，不承诺固定免费小时数。
- [PEFT 量化指南](https://huggingface.co/docs/peft/en/developer_guides/quantization)：NF4、双重量化、prepare_model_for_kbit_training。实现不代表已在所有显卡验证。
- GitHub Actions 不作为长期免费训练集群；Hugging Face 未来仅合规公开权重发布，需独立验收及明确发布授权，不自动上传；其他赠金服务仅有明确预算及授权时使用。

## 新增入口
- notebooks/RHMath-Micro-Colab.ipynb：打开 Colab，选择免费 GPU，依次运行；下载 ZIP。
- notebooks/RHMath-Micro-Kaggle.ipynb：在 Kaggle 导入，手动开启 GPU 和必要的网络访问，运行并下载 Output ZIP。
- rhmath_micro.cloud_train：统一 CPU / CUDA LoRA、CUDA NF4 QLoRA（单卡）；默认 Qwen 0.6B，固定 MiniCPM1B 与 Qwen Math1.5B 作为候选。CPU 使用 FP32，GPU 优先 BF16，否则 FP16；不自动降级为 CPU 或购买算力（显式 auto 模式允许 CPU）。实际 GPU、版本、显存与加速收益待验证。

```bash
python -m pip install -r requirements-cloud.txt
python -m rhmath_micro.cloud_train --device cuda --base qwen --precision lora --source original --steps 32 --context 1024 --minutes 30 --allow-download --out run-001
```

先完成32步原创八学科小实验，验证权重、吞吐、显存与前后配对得分；教师路线使用固定 OpenMathInstruct-2 revision/许可，保留既有准入、冻结 UGMathBench 排除、原创学科回放和完整目标，不采用测试集训练。教师准入不足或上下文不适配则停止，不自动放宽标准。训练目标与原始数据的逐步证明正确性仍需独立审查。每8次更新保留 safetensors 与 SHA256，记录父权重、数据键、监督 token 和模型固定版本。通过 --parent-adapter 与 --parent-manifest 显式热启动（仅相同底座、经过独立评测后采用）；不保存优化器、RNG、数据游标，不能称为精确断点恢复。跨精度/平台重新评测，不能保证位级一致。未完整运行及未评测权重不升级。

默认会话30分钟、最多60分钟、最多256步，单题软限时90秒，平台真实剩余额度须用户查看。限时非硬保证，下载、加载与单步可能超出；不安装付费服务、不自动续跑、不规避超时、不开多账号绕过额度、不上传私有数学资料。云端临时目录可能随会话清空；阶段落盘不是跨会话持久化，用户须及时手动下载。后续再实现授权持久存储、真正精确断点与经评测权重择优。GPU/QLoRA实际训练尚未执行，Notebook 和依赖兼容性仍需真测。

## 评测与优先级
1. 同一底座同数据、同更新预算、同评测输出上限，对照 CPU / GPU LoRA / QLoRA；记录总时间、监督token/s、峰值显存、内存、截断、gained/lost，分别报告教师与学科回放开发成绩。
2. 强教师最新实测 [48033079365](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48033079365) 教师1/4→1/4、学术2/4→1/4，未达升级门槛；优先检查数据分布、纠错与泛化。GPU 加速不意味着能力提升。
3. 逐步验证 Lite/Core；3B–4B/7B–8B 仍是条件性候选，未新增无资源验证的模型；不把短算例正确率当作研究生证明能力。
4. 精确恢复、独立盲测、模型卡、量化部署和人工授权发布为下一阶段。免费额度不保证实现超越 DeepSeek 的最终目标。


## 当前优先级调整
用户确认免费GPU暂不可用，转为 GitHub 研发及 [Windows本地低负载训练](WINDOWS-TRAINER.zh-CN.md) 主线。本文件的 Notebook 作为备用，不自动购买资源。
