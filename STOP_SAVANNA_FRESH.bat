@echo off
rem Savanna Fresh Cold-Chain Monitoring - stop everything this project started.
rem Delegates to scripts\stop_system.ps1 (single source of shutdown logic).
setlocal
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\stop_system.ps1" %*
set RC=%ERRORLEVEL%
if not "%RC%"=="0" (
  echo.
  echo Shutdown reported exit code %RC%. See the messages above.
  pause
  exit /b %RC%
)
timeout /t 3 >nul
endlocal
