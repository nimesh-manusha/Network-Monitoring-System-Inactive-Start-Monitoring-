@echo off
echo ========================================
echo Network Monitoring System - Quick Start
echo ========================================
echo.

echo Checking Python installation...
setlocal
set "PYTHON_CMD=python"

python --version >nul 2>&1
if %errorlevel% neq 0 (
    py -3 --version >nul 2>&1
    if %errorlevel% neq 0 (
        echo ERROR: Python is not installed or not in PATH.
        echo Install Python 3.7 or higher from https://www.python.org/downloads/ and rerun this script.
        pause
        exit /b 1
    )
    set "PYTHON_CMD=py -3"
)

echo Using command: %PYTHON_CMD%
%PYTHON_CMD% --version

echo.
echo Installing dependencies...
%PYTHON_CMD% -m pip install --upgrade pip >nul 2>&1
%PYTHON_CMD% -m pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo ERROR: Failed to install dependencies
    pause
    exit /b 1
)

echo.
echo Starting Network Monitoring System...
echo.
echo Dashboard will be available at: http://localhost:5000
echo Press Ctrl+C to stop the server
echo.

cd backend
%PYTHON_CMD% app.py
