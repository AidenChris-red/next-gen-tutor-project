@echo off
setlocal
cd /d "%~dp0"
set PYTHONUTF8=1
if not exist ".venv\Scripts\python.exe" (
  echo Run py -3.12 -m venv .venv and install requirements.lock first.
  pause
  exit /b 1
)
echo Open http://127.0.0.1:8765 in your browser. Stop with Ctrl+C.
".venv\Scripts\python.exe" -m ngt web
if errorlevel 1 pause
