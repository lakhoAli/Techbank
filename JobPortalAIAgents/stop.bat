 what @echo off
rem ============================================================
rem Stop the Job Portal AI Agents portal - kills port 8000
rem ============================================================
setlocal
set FOUND=0
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :8000 ^| findstr LISTENING') do (
    set FOUND=1
    echo Stopping Job Portal AI Agents - PID %%a
    taskkill /F /PID %%a
)
if "%FOUND%"=="0" echo Job Portal AI Agents is not running.
endlocal
