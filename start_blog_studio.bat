@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
title Trader315 Blog Studio v1.0.24

echo ============================================================
echo  Trader315 Blog Studio v1.0.24
echo  - Local web dashboard for blog.naver.com/trader315
echo  - Address: http://127.0.0.1:8766
echo  - Stop: close this window or press Ctrl+C
echo ============================================================
echo.

rem 1) python 3 인지 확인 (Microsoft Store 스텁 제외)
python -c "import sys; sys.exit(0 if sys.version_info[0]==3 else 1)" >nul 2>nul
if %errorlevel%==0 goto RUN_PY

rem 2) py 런처 확인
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
rem 3) 자동 업데이트 (v1.0.24) — 깃허브에 새 버전이 있으면 코드만 먼저 받아 옵니다.
rem    .env · data 폴더는 건드리지 않으며, 실패해도 아래 스튜디오 실행은 그대로 진행됩니다.
python auto_update.py
python blog_studio.py
goto END

:RUN_PY_LAUNCHER
rem 3) 자동 업데이트 (v1.0.24) — py 런처로 실행하는 PC
py -3 auto_update.py
py -3 blog_studio.py
goto END

:END
if errorlevel 1 (
  echo.
  echo [INFO] The server stopped with an error. See the message above.
  pause
)
