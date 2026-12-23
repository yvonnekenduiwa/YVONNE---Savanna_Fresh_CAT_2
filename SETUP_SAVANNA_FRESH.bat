@echo off
rem Savanna Fresh Cold-Chain Monitoring - first-time setup.
rem Delegates to scripts\setup.ps1 with -ExecutionPolicy Bypass so it works
rem even when Windows blocks PowerShell scripts (the default on many PCs).
setlocal
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\setup.ps1"
set RC=%ERRORLEVEL%
if not "%RC%"=="0" (
  echo.
  echo Setup failed with exit code %RC%. See the messages above.
  pause
  exit /b %RC%
)
echo.
echo Setup finished successfully. You can now run START_SAVANNA_FRESH.bat
pause
endlocal
