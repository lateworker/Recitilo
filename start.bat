@echo off
chcp 65001 >nul
set PYTHONUTF8=1
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
  echo Python not found. Please install Python 3.10+ and add it to PATH.
  pause
  exit /b 1
)
python server.py --open
if errorlevel 1 pause
