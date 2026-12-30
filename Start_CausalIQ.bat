@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  py -3.12 -m venv .venv || py -3.11 -m venv .venv || goto failed
)
if not exist ".venv\installed-v3" (
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto failed
  echo installed > ".venv\installed-v3"
)
".venv\Scripts\python.exe" prepare_data.py || goto failed
".venv\Scripts\python.exe" launch.py --groq
if errorlevel 1 goto failed
exit /b 0
:failed
echo Setup failed. Check your internet connection and Python 3.12 or 3.11 installation.
pause
exit /b 1
