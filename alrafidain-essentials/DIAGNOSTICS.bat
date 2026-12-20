@echo off
chcp 65001 >nul
cd /d "%~dp0"
venv\Scripts\python.exe -m snowfx diagnostics --data .\snowfx-data --out diagnostics.json
echo.
echo Report written to diagnostics.json ^(contains no evidence content, passwords or tokens^). Send it if you need help.
pause
