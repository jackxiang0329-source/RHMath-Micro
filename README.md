# RHMath-Micro

**Windows便携训练：** 解压源码ZIP后双击根目录 `START-TRAINING.bat`（已安装64位Python 3.11与Tkinter），首次联网安装依赖。图形界面选择移动硬盘数据目录，准备公开语料后开始/继续训练。同计划保存并恢复，完成后仍须独立评测；详见[本地训练手册](docs/LOCAL-TRAINING.zh-CN.md)。

面向单台16GB电脑的中文数学专用小模型。核心是模型自身的数学理解、知识内化、自主推理和完整证明，兼顾速度和准确率。长期挑战 DeepSeek V4.1 Flash 的数学能力，尚无超越结论。

## 文档导航

| 文档 | 唯一职责 |
|---|---|
| [AGENTS.md](AGENTS.md) | 每轮研发必须遵守的执行规则 |
| [研发总纲](docs/DEVELOPMENT.zh-CN.md) | 目标、模型架构、数据、优先级与验收 |
| [训练手册](docs/LOCAL-TRAINING.zh-CN.md) | Windows安装、硬件保护、训练与权重继承、免费GPU备用 |
| [使用手册](docs/USAGE.zh-CN.md) | 数学求解、长推理、自有资料与模块入口 |
| [实验账本](docs/EXPERIMENT-LEDGER.zh-CN.md) | 实测成绩、权重、失败、历史报告与CI |

## 当前主线

- Lite：Qwen3-0.6B / MiniCPM5-1B；默认Windows轻量CPU训练为Qwen3-0.6B。Core 1.5B–2B为中长期候选，更大模型须先验证资源。
- GitHub负责代码、测试及合规有界实验；本机负责长期低负载训练、私有资料与部署。Kaggle、Colab免费GPU暂不可用，保留备用。
- 已完成真实LoRA、DPO、证明权重重载等实验；形式证明V2仅是专项候选。近期长推导及强教师蒸馏未获稳定数学增益，不自动采用退化权重。
- 已有Windows训练管理器源码与软资源保护；Windows CI通过不等于用户真机训练通过。精确断点续训、自动温度监测、独立盲测、64K实际生成、正式EXE及通用数学能力仍待验证。

## 快速开始

Windows：安装64位 Python 3.11（含 Tcl/Tk），在仓库根目录运行：

```powershell
powershell -NoProfile -ExecutionPolicy RemoteSigned -File .\windows\install-local.ps1
```

以后双击 `windows/start-local.bat`。默认轻量模式，首次模型下载须主动勾选；先阅读[硬件保护与使用限制](docs/LOCAL-TRAINING.zh-CN.md)。

[Colab Notebook](notebooks/RHMath-Micro-Colab.ipynb) · [Kaggle Notebook](notebooks/RHMath-Micro-Kaggle.ipynb) · [GitHub Actions](https://github.com/jackxiang0329-source/RHMath-Micro/actions)

文档合并前的[完整历史快照](https://github.com/jackxiang0329-source/RHMath-Micro/tree/601bd14b557645ee264d15cd16640974616cf408/docs)保留全部原始说明和30份进度报告；不再为每轮实验新增Markdown。

## 数学能力与高速推理同步主线
GGUF量化、llama.cpp CPU推理、短推理蒸馏、量化前后数学能力对照均列P0，详见[研发总纲](docs/DEVELOPMENT.zh-CN.md)与[训练手册](docs/LOCAL-TRAINING.zh-CN.md)。真实数学正确率及完整证明优先，速度不以省略必要推导换取；当前量化性能尚待实际评测。

便携数据中心：`START-TRAINING.bat` → 选择移动硬盘目录 → 下载/续扫全部 → 冻结训练窗口 → 开始/继续训练；五个公开源及人工审核自有仓库入口，逐批事务续扫，详见本地训练手册。全库扫描不等于全库已训练。

## 公共 CPU 训练安装入口（2026-12-16）

统一复用 [install-cpu-training](.github/actions/install-cpu-training/action.yml)：固定 CPU PyTorch 2.9.1、`requirements-local.txt` 与 `pip check` 三步保持原样。8 个工作流（`cpu-resume`、`flash-distill`、`flash-recover`、`logic-preference`、`proof-obligation`、`proof-condition`、`reasoning-repair`、`reasoning-replay`）不再各自复制安装步骤。不同依赖配置（如公开语料额外依赖或旧版适配实验）继续保留，不混用版本。整理前提交 `bf14b773b9f909a09950e6f68962f768f8389612`；逐份将公共入口展开为原命令，核对完整工作流文本一致。此次只整理配置，提交跳过 push CI 以避免重复启动耗时训练；未重新安装依赖或执行真实训练，不改变历史实验成绩。
