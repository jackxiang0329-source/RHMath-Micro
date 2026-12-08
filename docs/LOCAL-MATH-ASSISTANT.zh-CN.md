# 本地 RHMath-Micro 数学助手实验入口
已训练的4.39 MiB LoRA 是附加权重，并非完整0.6B模型；固定基础模型需提前缓存。先执行完全可核验的符号/证书工具，成功时不会加载语言模型。否则可选加载固定训练产物的LoRA，限制192新token和提示长度。默认禁止联网下载模型，只有用户明确加 --allow-model-download 才访问公开权重源。返回 candidate_only 表明工具结果正确性仅限候选参数，必须由用户核对原题；不能自动承诺复杂题正确，也不将检索资料发给模型。
在 GitHub Actions [真实训练产物](https://github.com/jackxiang0329-source/RHMath-Micro/actions/runs/48013857588) 下载并解压至本地用户目录，adapter 子目录包含配置与 safetensors；训练产物仅14天保留。固定权重哈希会检查，不接受任意适配器。
```bash
python -m pip install -r requirements-academic.txt
python -m rhmath_micro.local_math_assistant "求 x^2 在 [0,1] 上的定积分"
# 如需模型路径，另安装CPU torch 2.9.1和requirements-compare.txt：
python -m rhmath_micro.local_math_assistant "复杂题目" --adapter-dir /path/to/adapter
```
测试用模拟模型核验快路径、候选状态和失败处理；真实模型训练与迁移评测独立进行。此入口尚未做完整Windows真机或真实本地模型端到端验证。