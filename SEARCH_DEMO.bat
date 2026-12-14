@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (echo Run SETUP_WINDOWS.bat first. & pause & exit /b 1)
if not defined ARCHIVE_USER_AGENT set /p ARCHIVE_USER_AGENT=Enter User-Agent including your contact email: 
if not defined ARCHIVE_USER_AGENT exit /b 1
if not exist projects\mexico\scenes.json .venv\Scripts\python.exe master.py init projects\mexico --srt examples\mexico.srt --topic "Mexico de antano" --place Mexico --year "1896-1960"
.venv\Scripts\python.exe master.py search projects\mexico --limit 2
set RESULT=%ERRORLEVEL%
.venv\Scripts\python.exe master.py report projects\mexico
start "" "%~dp0projects\mexico\review.html"
echo Search exit code %RESULT%. See search_errors.json and review.html.
pause
exit /b %RESULT%
