@echo off
cd /d "%~dp0"
if not defined YOUTUBE_API_KEY (
 echo Set YOUTUBE_API_KEY in the terminal first.
 exit /b 1
)
set "PYTHON=python"
if exist .venv\Scripts\python.exe set "PYTHON=.venv\Scripts\python.exe"
"%PYTHON%" market_research.py scan --profiles es_history,mx_nostalgia,es_nostalgia,us_latino --out artifacts/market
pause
