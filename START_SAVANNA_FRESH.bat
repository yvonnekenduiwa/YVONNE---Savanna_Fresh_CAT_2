@echo off
rem Savanna Fresh Cold-Chain Monitoring - start everything.
rem Delegates to scripts\start_system.ps1 (single source of startup logic).
setlocal
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\start_system.ps1" %*
set RC=%ERRORLEVEL%
if not "%RC%"=="0" (
  echo.
  echo Startup failed with exit code %RC%. See the messages above.
  pause
  exit /b %RC%
)
echo.
echo Savanna Fresh is starting. Dashboard: http://localhost:8501
timeout /t 6 >nul
endlocal
