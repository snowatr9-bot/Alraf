@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist venv\Scripts\python.exe (call INSTALL.bat || exit /b 1)
venv\Scripts\python.exe -m pip install -r requirements-dev.txt || (echo [FAIL] Could not install the test tools. & pause & exit /b 1)
venv\Scripts\python.exe -m snowfx selftest > test-results.txt 2>&1
venv\Scripts\python.exe -m pytest -q >> test-results.txt 2>&1
venv\Scripts\python.exe tests\hardening\check_api.py >> test-results.txt 2>&1
type test-results.txt | findstr /C:"passed" /C:"failed" /C:"error"
echo Full results: test-results.txt
pause
