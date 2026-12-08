# 64K数学深度推理预算与长上下文
用户新增要求：复杂数学题应支持至少64K推理预算。将64K（65536生成token）作为深度模式容量目标，而非每题最少生成量；最终目标128K上下文，必须给题面、历史和输出留空间。快/标准/深/max档分别2048/8192/32768/65536，用户可显式选择；未实现自动难度判定。短预算旧实验保留，不代表长推理上限。

底座：Qwen3-0.6B官方卡32K，固定config 40960，保守采用32768；Qwen2.5-Math-1.5B固定config 4096；MiniCPM5-1B官方卡131072，当前公开config 24层、2 KV头、128维，固定项目revision仍须运行时核对。来源：https://huggingface.co/Qwen/Qwen3-0.6B 、https://huggingface.co/Qwen/Qwen3-0.6B/blob/c1899de289a04d12100db370d81485cdf75e47ca/config.json 、https://huggingface.co/Qwen/Qwen2.5-Math-1.5B-Instruct/blob/ed26cc9ed72a89baf46a5fa98a1fdba10862ba75/config.json 、https://huggingface.co/openbmb/MiniCPM5-1B/blob/main/config.json 。不改RoPE，不将4K或32K底座强行声明64K；以固定版本实际AutoConfig和官方上限较小者限制。单批BF16理想KV缓存=2×层数×KV头数×头维×2字节×总token，MiniCPM公开配置64K总序列约1.5GiB（不含权重、框架、预填充临时张量、系统等）；不是16GB实测或OOM保证。超过预算明确拒绝，不静默截断。

本地新入口支持纯模型独立生成，默认仅缓存权重，不联网，显式--allow-download才下载公开模型。可选自定义题：
```bash
python -m rhmath_micro.long_reasoning --base minicpm --mode max --question "你的数学题" --out ~/.rhmath-micro/long-result.json
```
64K是最大生成预算，实际遇EOS停止；长推理可能耗时很长、错误积累、重复或超出实际内存，未完成64K压力测试。CI采用相同2个既有课程迁移题、BF16 CPU、2线程、2048新token，Qwen思考开/关和MiniCPM原生模板，贪心、无工具、无检索。以同一生成序列的256/512/1024/2048前缀统计完整终止与正确数，不能当各预算独立延迟实测，不能当盲测或整体数学正确率。首次仅探索预算/思考模式是否改善能力；未达到64K真实运行，不宣称64K数学推理已经成功。后续需要长推导训练数据、过程验证、不同长度训练及独立高难度题，不能仅调max_new_tokens代替训练。

## 自定义数学任务与训练权重入口
自定义--question默认general，--task proof保留量词与证明/反例要求，--task rational才要求精确整数或分数；既有两题数值评测提示不变。新增--adapter 与--adapter-manifest成对传入，核对固定底座名/版本及safetensors摘要、PEFT配置与本地路径，拒绝pickle权重；适配器来源须可信，哈希匹配不代表数学能力安全或正确。Proof-V2登记的manifest可用于本地下载并解压后的adapter目录（该权重只是受限形式策略训练，不适合作为自然语言数学通用默认）。--threads 1～16可显式调整CPU线程；--max-seconds是每道生成的软截止，逐token检查，不保证预填充/模型载入硬超时，0禁用。记录EOS、预算、软超时及其他停止原因，截断不作为正确。未实际执行新权重长推理或64K生成，不能宣称容量目标已达成。
