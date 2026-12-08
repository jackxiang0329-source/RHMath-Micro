$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $PSScriptRoot)
if (!(Test-Path ".venv-local\Scripts\python.exe")) {
    py -3.11 -m venv .venv-local
    if ($LASTEXITCODE -ne 0) { throw "需要安装 Python 3.11（64位）及 Tcl/Tk" }
}
$python = ".\.venv-local\Scripts\python.exe"
& $python -m pip install torch==2.9.1 --index-url https://download.pytorch.org/whl/cpu
if ($LASTEXITCODE -ne 0) { throw "CPU PyTorch 安装失败" }
& $python -m pip install "torch==2.9.1+cpu" -r requirements-local.txt
if ($LASTEXITCODE -ne 0) { throw "依赖安装失败" }
& $python -m pip check
if ($LASTEXITCODE -ne 0) { throw "依赖版本校验失败" }
& $python -m rhmath_micro.local_trainer
if ($LASTEXITCODE -ne 0) { throw "训练管理器启动失败" }
