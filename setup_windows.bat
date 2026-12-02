@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 goto try_python
set "RASTER_PYTHON=py -3"
goto create_environment
:try_python
where python >nul 2>nul
if errorlevel 1 goto missing_python
set "RASTER_PYTHON=python"
:create_environment
%RASTER_PYTHON% -c "import sys; sys.exit(sys.version_info < (3,10))"
if errorlevel 1 goto missing_python
if exist ".venv\Scripts\python.exe" goto install_dependencies
%RASTER_PYTHON% -m venv .venv
if errorlevel 1 goto failed
:install_dependencies
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m unittest discover -s tests -v
if errorlevel 1 goto failed
echo.
echo Setup and checks passed. Open run_demo.bat to start the demo.
exit /b 0
:missing_python
echo Python 3.10 or newer is required. Install Python and enable its launcher or PATH option.
exit /b 1
:failed
echo Setup failed. Read the error above, fix it, and run setup_windows.bat again.
exit /b 1
