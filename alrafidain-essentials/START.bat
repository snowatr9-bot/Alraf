@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist venv\Scripts\python.exe (
  echo First run: installing ...
  call INSTALL.bat || exit /b 1
)
venv\Scripts\python.exe -m snowfx start --data .\snowfx-data --port 8000 %*
if errorlevel 1 (echo. & echo [FAIL] Al-Rafidain Essentials did not start. See the reason above. Log: snowfx-data\logs\snowfx.log & pause & exit /b 1)
start "" http://127.0.0.1:8000
echo Al-Rafidain Essentials is running at http://127.0.0.1:8000 . Close it with STOP.bat
pause
