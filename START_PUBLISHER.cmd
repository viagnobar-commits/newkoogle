@echo off
setlocal
cd /d "%~dp0"
set "PY=py -3"
where py >nul 2>&1 || set "PY=python"
%PY% -c "import tkinter,sys; assert sys.version_info >= (3,10)" || goto missing
%PY% -c "import cryptography; assert int(cryptography.__version__.split('.')[0]) >= 43" >nul 2>&1
if errorlevel 1 (
 choice /m "Install cryptography for this Python"
 if errorlevel 2 exit /b
 %PY% -m pip install -r requirements.txt || goto fail
)
%PY% publisher.py
if errorlevel 1 goto fail
exit /b
:missing
echo Install Python 3.10+ with Tcl/Tk from python.org
:fail
pause
