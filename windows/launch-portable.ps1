$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $PSScriptRoot)
$env:PYTHONUTF8 = "1"
$venv = ".venv-portable"
$python = ".\$venv\Scripts\python.exe"
if (!(Test-Path $python)) {
    if (Get-Command py -ErrorAction SilentlyContinue) {
        py -3.11 -c "import sys,struct; assert sys.version_info[:2]==(3,11) and struct.calcsize('P')==8; import tkinter"
        if ($LASTEXITCODE -eq 0) { py -3.11 -m venv $venv }
    }
    if (!(Test-Path $python)) {
        if (!(Get-Command python -ErrorAction SilentlyContinue)) { throw "Python 3.11 x64 with Tkinter is required." }
        python -c "import sys,struct; assert sys.version_info[:2]==(3,11) and struct.calcsize('P')==8; import tkinter"
        if ($LASTEXITCODE -ne 0) { throw "Python 3.11 x64 with Tkinter is required." }
        python -m venv $venv
        if ($LASTEXITCODE -ne 0) { throw "venv failed." }
    }
}
& $python -c "import sys,struct; assert sys.version_info[:2]==(3,11) and struct.calcsize('P')==8; import tkinter"
if ($LASTEXITCODE -ne 0) { throw "Virtual environment invalid. Recreate .venv-portable after moving to another PC." }
if (!(Test-Path "$venv\portable-ready-v2")) {
    & $python -m pip install --no-cache-dir torch==2.9.1 --index-url https://download.pytorch.org/whl/cpu
    if ($LASTEXITCODE -ne 0) { throw "CPU PyTorch installation failed." }
    & $python -m pip install --no-cache-dir "torch==2.9.1+cpu" -r requirements-local.txt "datasets==4.4.1" "pyarrow==22.0.0" "ijson==3.4.0"
    if ($LASTEXITCODE -ne 0) { throw "Dependency installation failed." }
    & $python -m pip check
    if ($LASTEXITCODE -ne 0) { throw "Dependency check failed." }
    New-Item -ItemType File "$venv\portable-ready-v2" -Force | Out-Null
}
& $python -m rhmath_micro.portable_trainer
if ($LASTEXITCODE -ne 0) { throw "Trainer failed." }
