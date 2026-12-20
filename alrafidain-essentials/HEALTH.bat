@echo off
cd /d "%~dp0"
venv\Scripts\python.exe -m snowfx health --port 8000
if errorlevel 1 (echo Rafidain is NOT answering. Start it with START.bat) else (echo Rafidain is healthy.)
pause
