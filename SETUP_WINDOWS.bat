@echo off
cd /d "%~dp0"
py -3 -m venv .venv || goto fail
.venv\Scripts\python.exe -m pip install -r requirements.txt || goto fail
.venv\Scripts\python.exe -m unittest discover -s tests -p "test*.py" -v || goto fail
.venv\Scripts\python.exe tests\smoke.py || goto fail
where ffmpeg >nul 2>&1 || echo FFmpeg missing. Install separately and reopen terminal.
echo Setup complete. Read README.md. Run SEARCH_DEMO.bat to search.
pause
exit /b 0
:fail
echo Setup failed. Check error above.
pause
exit /b 1
