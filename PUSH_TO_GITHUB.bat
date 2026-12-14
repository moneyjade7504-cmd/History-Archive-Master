@echo off
setlocal
cd /d "%~dp0"
where git >nul 2>&1
if errorlevel 1 (
  echo Install Git for Windows first: https://git-scm.com/download/win
  pause
  exit /b 1
)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0PUSH_TO_GITHUB.ps1"
if errorlevel 1 (
  echo Import failed. Read the error above. No force push was attempted.
  pause
  exit /b 1
)
echo Done. Check https://github.com/moneyjade7504-cmd/History-Archive-Master
pause
