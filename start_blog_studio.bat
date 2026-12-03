@echo off
rem ---------------------------------------------------------------------------
rem  Trader315 Blog Studio v1.0.25 - launcher
rem  Keep this file ASCII-only with CRLF line endings. Windows cmd.exe breaks a
rem  .bat that has Korean text or LF-only line endings ("is not recognized as an
rem  internal or external command").
rem ---------------------------------------------------------------------------
chcp 65001 >nul
setlocal
cd /d "%~dp0"
title Trader315 Blog Studio v1.0.25

echo ============================================================
echo  Trader315 Blog Studio v1.0.25
echo  - Local web dashboard for blog.naver.com/trader315
echo  - Address: http://127.0.0.1:8766
echo  - Stop: close this window or press Ctrl+C
echo ============================================================
echo.

rem 1) Python 3 check (skips the Microsoft Store stub)
python -c "import sys; sys.exit(0 if sys.version_info[0]==3 else 1)" >nul 2>nul
if %errorlevel%==0 goto RUN_PY

rem 2) py launcher check
py -3 -c "import sys; sys.exit(0 if sys.version_info[0]==3 else 1)" >nul 2>nul
if %errorlevel%==0 goto RUN_PY_LAUNCHER

echo [ERROR] Python 3 was not found on this PC.
echo.
echo  1) Download Python 3.10 or newer: https://www.python.org/downloads/
echo  2) During install, check "Add python.exe to PATH"
echo  3) Run this file again.
echo.
pause
exit /b 1

:RUN_PY
rem 3) Auto update first (v1.0.25) - pulls newer code from GitHub when available.
rem    .env and the data folder are never touched; a failure here still starts the studio.
python auto_update.py
python blog_studio.py
goto END

:RUN_PY_LAUNCHER
rem 3) Auto update first (v1.0.25) - for PCs that use the py launcher.
py -3 auto_update.py
py -3 blog_studio.py
goto END

:END
if errorlevel 1 (
  echo.
  echo [INFO] The server stopped with an error. See the message above.
  pause
)
