@echo off
rem ---------------------------------------------------------------------------
rem  Trader315 Blog Studio v1.0.34 - Korean-named launcher.
rem  Keep this file ASCII-only with CRLF line endings (see start_blog_studio.bat).
rem  All work happens in start_blog_studio.bat: auto update, then the studio.
rem ---------------------------------------------------------------------------
chcp 65001 >nul
cd /d "%~dp0"
call "%~dp0start_blog_studio.bat"
