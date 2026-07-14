@echo off
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :5000') do (
    if not "%%a"=="" taskkill /f /pid %%a >nul 2>&1
)
echo Issue app stopped.
pause
