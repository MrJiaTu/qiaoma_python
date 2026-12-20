@echo off
setlocal
set "launcher="
py -3 -I -c "import sys;sys.exit(sys.version_info < (3, 10))" >nul 2>&1
if not errorlevel 1 set "launcher=py -3"
if not defined launcher (
    python -I -c "import sys;sys.exit(sys.version_info < (3, 10))" >nul 2>&1
    if not errorlevel 1 set "launcher=python"
)
if not defined launcher (
    echo Qiaoma requires Python 3.10+.
    echo https://www.python.org/downloads/windows/
    if "%~1"=="" pause
    exit /b 1
)
%launcher% -I -X utf8 "%~dp0start.py" %*
set "result=%errorlevel%"
if not "%result%"=="0" if "%~1"=="" pause
exit /b %result%
