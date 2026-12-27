@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto end
set OPEN_BROWSER=1
.venv\Scripts\python.exe server.py
:end
pause
