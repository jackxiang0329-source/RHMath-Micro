# RHMath-Micro 统一训练手册

## 1. 平台与安装

现行路线：GitHub研发、测试及有界公开实验；本地Windows16GB受控长期训练和私有资料；Kaggle/Colab免费GPU暂不可用，保留备用。禁止自动购买资源、收费API、多账号绕配额或上传私有产物。

安装64位 Python 3.11（含 Tcl/Tk），下载/克隆仓库，在根目录PowerShell执行：

```powershell
powershell -NoProfile -ExecutionPolicy RemoteSigned -File .\windows\install-local.ps1
```

首次安装CPU PyTorch及依赖，之后双击 `windows/start-local.bat`，或在虚拟环境运行 `python -m rhmath_micro.local_trainer`。不修改全局安全策略；首次模型下载需明确勾选，之后可使用本地缓存。当前是源码GUI，非签名EXE，尚未在用户电脑完成真实训练。安装及下载需额外磁盘空间。

| 参数 | 轻量（默认） | 均衡（轻量真机验证后） |
|---|---:|---:|
| Qwen3-0.6B CPU FP32 LoRA | rank8 / batch1 | 同左 |
| 线程 | 2 | 4 |
| 更新步数 | 32 | 64 |
| 软会话 | 30分钟 | 60分钟 |
| 训练上下文 / 输出预算 | 512 / 256 | 同左 |
| 公开开发题 | 8 | 8 |

管理器提供预检、明确下载授权、训练、日志、协作停止、经复核父权重热启动。默认不启用均衡，不开机自启。公共试训输出 `~/.rhmath-micro/public-runs`，active.lock防重复；崩溃遗留锁仅在确认无训练进程后删除。私有训练独立，不自动上传。

## 2. 硬件保护与时间

正常规格内负载一般不会直接损坏硬件，但发热、风扇、SSD分页与写入、笔记本电池高温及供电带来自然损耗。保持散热畅通，使用厂商默认功耗和保护，不超频、不禁用温控、不无人值守高负载。初期空闲时每次30分钟、每日1–2小时；尽量低于80℃为保守参考，真实上限按具体硬件厂商规格。异常高温、气味、关机或持续降频立即停止。

```bash
python -m rhmath_micro.resource_preflight --planned-gib 7 --reserve-gib 3
```

- 启动检查当前可用物理内存≥10GiB（7GiB计划增量+3GiB余量），管理器输出目录启动至少10GiB磁盘空间。
- 运行期软检查：可用内存≥3GiB、进程RSS目标≤10GiB、输出盘≥5GiB；Linux可识别核心温度传感器≥80℃停止。Windows通常缺少可用psutil温度读数，必须手动观察。加载、单步和保存瞬时峰值可能越界；线程数不是硬功耗限制。
- 预检Windows使用GlobalMemoryStatusEx、Linux用MemAvailable，退出码2表示不足或无法读取；不启动训练。保存每8步完整阶段及SHA256，资源不足保留之前阶段，用户停止在安全步骤后保存。
- 时间估算：目标监督token÷同配置本机实测token/s÷3600。假设30–100 token/s：100万约2.8–9.3小时、1000万约28–93小时、1亿约278–926小时；未含评测/下载/冷却/重训，不是用户真机速度，不保证数学增益。先试训再按实测定长期计划。

## 3. 公开训练命令与跨平台

```bash
python -m rhmath_micro.cloud_train --device cpu --base qwen --source original --precision lora --steps 32 --context 512 --eval-tokens 256 --dev-per-topic 1 --minutes 30 --local-guard --out run-001
```

默认仅缓存模型；需要公开权重下载时显式加 `--allow-download`。CPU预检、固定模型、完整目标不截断、greedy配对开发评测。管理器是优先本机入口，命令例须在非Git目录指定输出或自行保证产物不提交。现行默认学习率2e-5，可选1e-5、5e-5，降低学习率只是待检验假设；记录训练种子、token和生成预算。训练为后评测预留基线耗时1.2倍或60秒，仍是软预算。

备用GPU：导入 [Kaggle Notebook](../notebooks/RHMath-Micro-Kaggle.ipynb) 或 [Colab Notebook](../notebooks/RHMath-Micro-Colab.ipynb)，手动登录、选择实际可用免费GPU及网络、运行小实验；显式CUDA无GPU时停止，不自动购买或切换CPU。依赖 `requirements-cloud.txt`，CUDA LoRA、BF16/FP16及兼容单卡NF4 QLoRA入口已实现，未真实GPU验证。OpenMath教师路线需固定UGMathBench排除数据、许可、足量完整目标与原有课程回放，禁止训练测试题。云端临时会话可能清除阶段产物，手动下载ZIP。官方说明：[Kaggle](https://www.kaggle.com/docs/notebooks)、[Colab](https://research.google.com/colaboratory/faq.html)。

## 4. 有效学习与权重继承

`training_gain.assess_gain` 检查同题、同域、完整前后记录，分学科逐题得失。旧题丢失或任一道原本完整的题变成截断（即使总截断数不变）判 `reject_regression`，即使净正确率增加；记录不全判 `incomplete`；无新增正确或速度收益判 `no_demonstrated_gain`。新增正确且无退化为 `development_candidate`；正确不变、至少一题正确且总生成耗时下降≥10%为 `speed_candidate`，须重复测速。严格初筛可能误拒有价值波动，不是统计显著性检验。

所有结果默认 `promotion=not_approved`；独立未见题、旧知识、跨学科与完整证明复核合格才允许主力候选。管理器核验最终阶段、运行身份、权重SHA、开发收益，仍须人工确认独立评测。不得自动继承退化权重。显式 `--parent-adapter` 与 `--parent-manifest` 必须成对；公开训练命令与管理器共用收益门槛，核对最终阶段、计划/实际更新数、监督token、停止原因及对应adapter路径，底座和revision一致，只使用可信safetensors，不加载pickle。仍须人工确认独立未见评测；本地JSON和哈希不构成可信评审签名。旧阶段缺少必要元数据时拒绝热启动。阶段热启动重建优化器及数据顺序；真正精确断点需保存优化器、随机数状态、数据游标、配置，尚未完成。训练损失下降不代表数学学习。

## 5. 私有数学资料训练

在授权本机读取固定Git提交的JSON题解或成对TeX exercise/solution；先审核版权与完整数学推导，明确哈希和train分区，排除评测、符号链接和重复题；人工审核声明不是机器证明，近似污染仍需人工检查。详见[使用手册](USAGE.zh-CN.md)。

```bash
python -m rhmath_micro.local_sft build --manifest ~/.rhmath-micro/approved.json --out ~/.rhmath-micro/private-train.jsonl
python -m rhmath_micro.local_sft train --corpus ~/.rhmath-micro/private-train.jsonl --sha256 <已审阅语料SHA256> --out ~/.rhmath-micro/session-001 --steps 128 --max-seconds 1800
```

需要已缓存固定Qwen底座。CPU FP32/rank8/1024上下文、最多512步、会话60–3600秒；不截断目标，不联网、不打印私有文本，清单及权重仅非Git的 `~/.rhmath-micro`。输出 stage-NNNN/adapter 和阶段metrics.json，顶层metrics记录已保存步数。仅经独立评测合格父权重显式热启动；私有入口目前无独立能力评测和真实私有训练。

## 开源底座选模与纠错

`rhmath_micro.reasoning_repair --screen-only --out <新目录>` 对候选底座进行无工具选模，并保存选中模型在训练题上的实际错答。独立纠错会话使用 `--reuse-screen <选模产物目录> --out <新目录>`，重验数据摘要、题目顺序和逐题评分，仅用经核对的训练错题和正确推导更新。GitHub Actions 可手动选择 `screen` 或 `repair`，后者填写尚未过期的同仓库运行 ID 和完整产物名称。评分协议更新后应生成同版本的新选模产物。两种入口默认使用本地模型缓存，命令行显式加 `--allow-download` 时获取固定公开权重。

## 6. 待验收与历史来源

Windows真实安装/运行、温度自动保护、精确恢复、独立权重择优、签名EXE、GPU真实训练与完整64K仍未验证或实现。以[实验账本](EXPERIMENT-LEDGER.zh-CN.md)更新真实结果。原[Windows说明](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/WINDOWS-TRAINER.zh-CN.md)、[双轨硬件保护](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/LOCAL-TRAINING.zh-CN.md)、[云端](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/CLOUD-TRAINING.zh-CN.md)、[有效学习](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/TRAINING-GAIN.zh-CN.md)、[私有SFT](https://github.com/jackxiang0329-source/RHMath-Micro/blob/601bd14b557645ee264d15cd16640974616cf408/docs/LOCAL-SFT.zh-CN.md)原文保留。

### 0.8B蒸馏阶段保护
公开Flash蒸馏实验支持 `--train-only` 与 `--minutes 20/30/40`，每2步保存完整阶段适配器及摘要；可与独立评测分离，避免后测挤占训练会话。原归档使用专门恢复入口进行同题前后配对评测，不自动采用权重。此为实验命令，不是Windows GUI默认选项；未证明0.8B比现有Lite/Core更快。阶段权重不能视为优化器精确恢复，未获独立收益前不得续训为主力。

### CPU GGUF专项入口（P0）
固定 llama.cpp 源码版本 `7750660a933495cf730681049e9e030855de319b`（[上游](https://github.com/ggml-org/llama.cpp/tree/7750660a933495cf730681049e9e030855de319b)），先构建CPU llama-server/llama-quantize，独立转换环境安装其固定requirements。`python -m rhmath_micro.gguf_prepare --llama <源码目录> --out <新非Git目录> --allow-download` 将固定公开Qwen2.5-Math-1.5B转换为F16再量化Q4_K_M并生成SHA256清单；默认只读缓存。`python -m rhmath_micro.gguf_bench --server <llama-server路径> --f16 <F16文件> --q4 <Q4文件> --manifest <清单> --out <新非Git目录> --threads 2` 运行同题本机loopback评测，禁外部工具、每次只加载一个模型，内存软限制及结束后关闭进程。Windows多配置CMake可能需将Release二进制整理至build/bin；尚未实测，不作为一键安装已达标。只归档指标、清单、逐题输出和日志，不上传大模型文件。此基准仅原始底座，量化前后结果不代表训练后模型；TTFT包括HTTP及首片段开销，需真机重复测速。

分级推理实验（复用已验证的本地GGUF转换产物）：`python -m rhmath_micro.adaptive_inference --server <llama-server> --q4 <Q4文件> --manifest <转换清单> --out <新非Git目录> --threads 2`。仅公开开发题，不调用工具；总生成上限384 token、总软时间60秒，短答上限96 token/15秒，必要时重算且计入首轮消耗。保持单进程、交替顺序。初始F16/Q4试验未结束，不自动启动新的模型构建。此策略是完成度启发式，并不能识别所有错误答案；不得默认部署。

四精度扩展：`gguf_prepare --extra-precisions` 在同一F16上直接生成Q4_K_M/Q5_K_M/Q8_0，需要转换盘至少12GiB空余（缓存额外占用）；`python -m rhmath_micro.quant_precision --server <llama-server> --models <转换目录> --out <新非Git目录> --threads 2` 做18题同机对照，每次只加载一个模型。仅保留日志与清单，不自动上传大权重。首轮Q4实测32.85 token/s但丢失原正确题，不能默认启用，Windows真实性能未核验。

### CPU断点续训实验入口（未纳入GUI默认）
在相同Python/torch/PEFT版本及硬件设置下，公开Qwen CPU FP32原创LoRA命令追加 `--local-guard --checkpoint-state --steps 8 --session-steps 4`，先做四步。第二次保持底座、训练种子、总步数、上下文、学习率、线程、评测预算不变，去掉 `--session-steps 4` 并指定 `--resume-stage <第一次输出>/stage-0004`、不同输出目录；初始基线与优化器/RNG从阶段恢复。仅安全保存后的完整阶段可恢复，旧普通adapter不兼容；勿从第三方未知归档加载。显式同计划恢复不是新计划父权重晋级，全部更新完成后才评测。当前仅CPU公开课程，Windows真机及实际训练等价性待验收。

### 大规模公开语料训练入口
安装 datasets==4.4.1 后，在非Git输出目录运行（先准备官方冻结排除目录；可另提供独立评测题的规范化SHA256，每行一个）：

```bash
python -m rhmath_micro.public_corpus --blocked <冻结排除目录> --out <新语料目录> --cap 100000 --openmath-scan 1000000 --r1-scan 93733
````
使用语料目录manifest.json实际sha256，以下为CPU分段实验，先验证资源与短会话再扩大计划；需手动授权模型下载。默认语料筛选不等于训练完10万条；R1长度超预算的完整轨迹不会强制截断。

```bash
python -m rhmath_micro.cloud_train --source public --corpus <语料目录> --corpus-sha256 <实际SHA256> --base math --device cpu --cpu-dtype bfloat16 --precision lora --local-guard --checkpoint-state --public-train-only --steps 4096 --session-steps 32 --context 1024 --minutes 30 --allow-download --out <新训练目录>
````
恢复保持同计划、语料SHA、offset、模型、dtype、上下文、学习率、线程和 --public-train-only，追加 --resume-stage <已保存阶段>、使用新输出目录。阶段metrics及训练metrics区分计划游标和已保存游标。训练模式不声称能力增益；去掉 --public-train-only 可执行公开配对开发验收，但不能将仅训练阶段冒充已验收父权重。GPU可用时使用 --device cuda --precision qlora，暂不支持此路线精确GPU优化器恢复，禁止默默回退CPU。当前分段语料实验及Windows真机均待真实验证。

## Windows便携训练工作站（新增入口）
解压源码ZIP，双击根目录 `START-TRAINING.bat`。需要已有64位Python 3.11及Tkinter；首次自动创建 `.venv-portable`、联网安装CPU依赖，后续直接启动。无需管理员权限或付费API；脚本仅对本次PowerShell进程设执行策略。程序可解压到移动硬盘，图形界面选择独立数据目录（默认程序旁的 RHMath-Micro-data）；训练子进程HF/torch缓存、临时目录、公开语料、权重与日志置于所选目录。系统和Python自身仍可能使用系统盘。先预检10GiB可用内存及20GiB空余盘；勾选允许联网，点击准备公开语料（固定UGMathBench排除及OpenMath分片，最多2000条），完成后点击开始/继续训练。固定Qwen2.5-Math-1.5B BF16 CPU两线程，256步计划，每次16步、30分钟软时限，自动选择同计划最高有效保存阶段并校验SHA、配置与游标；每次新目录保存，不覆盖旧阶段，达到256步停下，不自动重开。用户可点击保存并停止，等待进程退出；语料准备阶段暂不支持协作停止。权重未经独立评测禁止晋级，GUI暂未接入私有数据及GGUF转换。新GUI/移动硬盘真机尚未验证，原试训入口保留。换电脑或盘符变更时虚拟环境可能需要重建；不要删除数据目录。遗留active.lock仅在确认无训练进程后手动清除。

## 数学数据中心（全部公开分片）
新版START-TRAINING.bat自动补充ijson等依赖；选择独立移动硬盘目录，勾选联网并点击下载/续扫全部。OpenMathInstruct-2扫描完整train而非重复1M/2M/5M子集；OpenR1扫描data与extended训练分片；Numina仅train；MetaMathQA和MathInstruct原始JSON逐条流式读取。首次登记固定提交、数据卡许可和分片大小，之后不随main变化。SQLite每128行事务同时提交去重记录和游标，断线后复用Hugging Face下载缓存，重新打开未完分片跳过已提交行；暂停在下载或批次边界，不保证瞬时停止。保留20GiB磁盘余量，全部原始数据可能很大。质量层reference_agreement仅表示参考终答一致；Numina/MetaMathQA/MathInstruct仅终答教师标签，需显式勾选进入训练窗口；MathInstruct只放行明确MATH训练CoT子集，其余筛除，原始文件仍缓存。非数值证明、超上下文轨迹、近似重复与数学错误不能由此自动全部解决。自有仓库选择已有逐题审核JSON清单（local_sft.build格式，固定Git提交、路径、JSON pointer、审核摘要、权利和数学审核）；只读本地Git，不自动下载整个账户，不上传私有题解；只有明确勾选才混入窗口，私有权重不得上传。冻结训练窗口最多20000条、按来源轮流抽取，计划256或1024步，每次16步同计划恢复，不覆盖旧public-corpus。全部扫描与窗口训练分离；跨窗口权重继承仍需独立评测，尚未实现全库无界自动续训。默认保守只训练参考终答一致资料；保留快速2000条试训入口。全部数据下载、Windows真机尚待验证。

### V2.1 界面修复
Windows真机已反馈V2启动成功，但底部按钮因窗口高度/显示缩放被裁切。V2.1将6个主要按钮固定在最上方两行三列，窗口按屏幕尺寸限制初始大小，日志区域最后布局且可压缩，不修改训练计划、语料、缓存及权重格式。已有安装可关闭客户端后仅替换 rhmath_micro/portable_trainer.py 并重新启动，无需重装依赖；同一数据目录继续使用。尚需用户真机确认修复。

### V2.2 16GB Windows 内存门槛修复
用户真机反馈系统占用38%时旧10GiB统一门槛阻止下载。数据处理预检改为5GiB可用（2GiB增量+3GiB余量），固定数学1.5B BF16 CPU LoRA两线程1024上下文的便携训练改为9GiB（6+3），其他训练路线保持原门槛。该训练子进程在导入PyTorch之前检查完整预算，运行时3GiB余量、10GiB RSS及磁盘保护不变；数据中心分片与批次检查3GiB余量。依据Linux实际训练约5.26GiB峰值，非Windows实测，不保证每台16GB机器均能完成训练。更新四个Python模块即可，无需重装依赖或重建数据。关闭客户端后覆盖源码，保留原环境和数据目录。
