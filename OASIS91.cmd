@echo off
setlocal
if /i "%~1"=="bt-settings" goto phone
call "%~dp0OASIS90.cmd" settings
exit /b %errorlevel%
:phone
call "%~dp0OASIS90.cmd" bt-settings
exit /b %errorlevel%
