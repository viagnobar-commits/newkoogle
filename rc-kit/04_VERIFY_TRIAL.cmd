@echo off
setlocal DisableDelayedExpansion
cd /d "%~dp0"
set "PYTHONHOME="
set "PYTHONPATH="
"runtime\windows-x64\python.exe" -X utf8 verify_windows_trial.py
set "RC=%errorlevel%"
echo Exit code: %RC%
pause
exit /b %RC%
