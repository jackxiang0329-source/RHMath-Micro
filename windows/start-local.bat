@echo off
cd /d "%~dp0.."
if not exist ".venv-local\Scripts\python.exe" (
  echo Please run windows\install-local.ps1 first.
  pause
  exit /b 1
)
".venv-local\Scripts\python.exe" -m rhmath_micro.local_trainer
if errorlevel 1 pause
