
@echo off
title Job Portal AI Agents
cd /d "%~dp0"

echo ==========================================
echo Starting Job Portal AI Agents
echo ==========================================
echo.

echo Checking Python...
python --version
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH.
    pause
    exit /b 1
)

echo.
echo Starting application...
python run.py

echo.
echo Application stopped or failed to start.
pause
