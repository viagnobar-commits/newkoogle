@echo off
setlocal DisableDelayedExpansion
cd /d "%~dp0" || goto extract
if not exist "new_koogle_hub.py" goto extract
if not exist "nk_windows_quickstart.py" goto extract
title NEW KOOGLE - Safe Start R1
set "PYTHONHOME="
set "PYTHONPATH="
set "PYTHONUTF8=1"
set "NK_LAN_MODE="
set "NK_START_LOG=%~dp0NEW_KOOGLE_START_LOG.txt"
> "%NK_START_LOG%" echo NEW KOOGLE Safe Start R1 - Windows - %DATE% %TIME%
if errorlevel 1 goto writable
echo [START] NEW KOOGLE Safe Start R1
echo [LOG] "%NK_START_LOG%"
set "PYEXE="
set "FORCE="
set "MODE=--core-only"
set "NO_BROWSER="
:args
if "%~1"=="" goto select
if /i "%~1"=="--embedded" set "FORCE=1"
if /i "%~1"=="--check" set "MODE=--check"
if /i "%~1"=="--core-only" set "MODE=--core-only"
if /i "%~1"=="--install-only" set "MODE=--install-only"
if /i "%~1"=="--no-browser" set "NO_BROWSER=--no-browser"
shift
goto args
:select
if defined FORCE goto bundled
if defined NK_PYTHON_EXE call :candidate "%NK_PYTHON_EXE%"
if defined PYEXE goto installed
for %%V in (315 314 313 312 311 310) do if not defined PYEXE call :candidate "%LOCALAPPDATA%\Programs\Python\Python%%V\python.exe"
for %%V in (315 314 313 312 311 310) do if not defined PYEXE call :candidate "%ProgramFiles%\Python%%V\python.exe"
for %%P in (python.exe) do if not defined PYEXE call :candidate "%%~$PATH:P"
if defined PYEXE goto installed
:bundled
set "NK_PYTHON_MODE=bundled"
call :candidate "%~dp0runtime\windows-x64\python.exe"
if not defined PYEXE goto no_python
goto run
:installed
set "NK_PYTHON_MODE=installed"
:run
echo [PYTHON] %NK_PYTHON_MODE% "%PYEXE%"
>>"%NK_START_LOG%" echo [PYTHON] %NK_PYTHON_MODE% "%PYEXE%"
if /i "%MODE%"=="--install-only" goto media
"%PYEXE%" -X utf8 -u "%~dp0nk_windows_quickstart.py" %MODE% %NO_BROWSER%
set "RC=%ERRORLEVEL%"
goto finish
:media
echo [MEDIA] Only missing tools will be offered for installation.
"%PYEXE%" -X utf8 -u "%~dp0nk_dependencies.py" --install-only
set "RC=%ERRORLEVEL%"
goto finish
:finish
>>"%NK_START_LOG%" echo [EXIT] %RC%
echo.
echo Exit code: %RC%
echo Log: "%NK_START_LOG%"
if not "%RC%"=="0" echo If startup failed, send the error messages from this log.
pause
exit /b %RC%
:candidate
if "%~1"=="" exit /b 0
if not exist "%~1" exit /b 0
rem Avoid Windows Store alias / installer stubs.
set "CANDIDATE=%~f1"
if /i not "%CANDIDATE:\Microsoft\WindowsApps\=%"=="%CANDIDATE%" exit /b 0
echo [CHECK PYTHON] "%~1"
>>"%NK_START_LOG%" echo [CHECK PYTHON] "%~1"
"%~1" -E -X utf8 -c "import sys,sqlite3,ssl,ctypes,zlib,hashlib,concurrent.futures,xml.etree.ElementTree; print(sys.version); sys.exit(0 if sys.version_info >= (3,10) else 1)" >>"%NK_START_LOG%" 2>&1
set "PRC=%ERRORLEVEL%"
>>"%NK_START_LOG%" echo [PYTHON PROBE EXIT] %PRC%
if "%PRC%"=="0" set "PYEXE=%~f1"
exit /b 0
:no_python
echo [ERROR] No working Python 3.10+ found, including bundled Python.
echo Read "%NK_START_LOG%" for details.
>>"%NK_START_LOG%" echo [ERROR] Both Python selection paths failed.
pause
exit /b 1
:extract
echo [ERROR] Required files not found. Extract ALL files from the ZIP first.
pause
exit /b 1
:writable
echo [ERROR] Unable to write the startup log. Extract to a writable folder, e.g. Documents.
pause
exit /b 1
