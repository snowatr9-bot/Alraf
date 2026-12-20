@echo off
chcp 65001 >nul
cd /d "%~dp0"
setlocal
set "PY="
for %%C in ("py -3.13" "py -3" "python") do if not defined PY (%%~C -c "import sys; sys.exit(0 if sys.version_info>=(3,11) else 1)" >nul 2>nul && set "PY=%%~C")
if not defined PY (
  echo [FAIL] Python 3.11 or newer was not found. Install Python 3.13 ^(64-bit^) from https://www.python.org/downloads/ and tick "Add Python to PATH", then run INSTALL.bat again.
  pause & exit /b 1
)
echo Using: %PY%
if not exist venv\Scripts\python.exe (
  echo Creating the environment in venv ...
  %PY% -m venv venv || (echo [FAIL] Could not create the environment. & pause & exit /b 1)
)
if exist wheels (
  echo Offline mode: installing from the "wheels" folder ...
  venv\Scripts\python.exe -m pip install --no-index --find-links wheels -r requirements.txt
) else (
  echo Installing requirements ^(needs internet the first time; use a "wheels" folder for offline installs, see docs\WINDOWS.md^) ...
  venv\Scripts\python.exe -m pip install -r requirements.txt
)
if errorlevel 1 (echo [FAIL] Installing the requirements failed. See the messages above. & pause & exit /b 1)
echo ok> venv\.installed
echo.
echo Checking the installation ...
venv\Scripts\python.exe -m snowfx doctor
if errorlevel 1 (echo [FAIL] The self-check found problems. Fix the lines marked FAIL. & pause & exit /b 1)
echo.
echo Installation finished. Start the program with START.bat
pause
