@echo off
chcp 65001 >nul
rem Trader315 Blog Studio v1.0.23 — 한글 이름 실행 파일.
rem 실제 실행은 start_blog_studio.bat 이 합니다 (자동 업데이트 → 스튜디오 실행).
cd /d "%~dp0"
call "%~dp0start_blog_studio.bat"
