@echo off
rem Builds PyMonitor.exe. Creates the .venv virtual environment first if needed.
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Creating virtual environment in .venv ...
    py -3 -m venv .venv 2>nul || python -m venv .venv
    if not exist ".venv\Scripts\python.exe" (
        echo Could not create .venv. Install Python 3.10 or newer from https://www.python.org and try again.
        exit /b 1
    )
)

".venv\Scripts\python.exe" build.py %*
exit /b %errorlevel%
