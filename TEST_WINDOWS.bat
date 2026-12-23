@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Run START_WINDOWS.bat once before testing.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -m unittest discover -v
set "result=%errorlevel%"
pause
exit /b %result%
