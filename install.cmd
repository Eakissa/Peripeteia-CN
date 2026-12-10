@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
set "action=menu"
if not "%~1"=="" set "action=%~1"
if exist "%~dp0peripeteia-cn-runtime\python.exe" (
    "%~dp0peripeteia-cn-runtime\python.exe" -B -X utf8 "%~dp0install.py" --switch "%action%"
    goto :done
)
where py >nul 2>&1
if errorlevel 1 (
    python -B -X utf8 "%~dp0install.py" --switch "%action%"
) else (
    py -3 -B -X utf8 "%~dp0install.py" --switch "%action%"
)
:done
set result=%errorlevel%
if "%~1"=="" pause
exit /b %result%
