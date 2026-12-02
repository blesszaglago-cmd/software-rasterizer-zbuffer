@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto launch
call setup_windows.bat
if errorlevel 1 goto failed
:launch
".venv\Scripts\python.exe" main.py
if errorlevel 1 goto failed
exit /b 0
:failed
echo.
echo The demo could not start. Read the error above.
pause
exit /b 1
