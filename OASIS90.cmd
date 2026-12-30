@echo off
setlocal
cd /d "%~dp0"
set "PYTHONPATH=%CD%\tools;%CD%\tests;%CD%\src"
set "PYTHONUTF8=1"
set "OASIS_SETTINGS_UI="
set "OASIS_PC52_REAR="
set "OASIS_PC52_PLANES="
set "OASIS_PC52_SCAN="
set "OASIS_PC52_GUIDE="
set "OASIS_PC52_PRESENT="
set "GD13MY_DEV_ROOT=%CD%\.."
set "GD13MY_HOME_CC=%LOCALAPPDATA%\i30-phase5-tools\arm-gnu-14.2\bin\arm-none-eabi-gcc.exe"
set "GD13MY_HOME_EXPORTS=%CD%\..\Tools\phase1-rom.json"
set "TEMP=%CD%\..\Temp"
set "TMP=%TEMP%"
set "VENV=%LOCALAPPDATA%\i30-phase2-venv\Scripts"
if not exist "%VENV%\pythonw.exe" exit /b 1
if /i "%~1"=="settings" goto settings
if /i "%~1"=="bt-settings" goto btsettings
if /i "%~1"=="recover" goto recover
if /i "%~1"=="sound" goto sound
if /i "%~1"=="levels" goto levels
if /i "%~1"=="live" goto live
if /i "%~1"=="bt-fast" goto quick
if /i "%~1"=="bt-media95" goto media95
if /i "%~1"=="bt-media96" goto media96
if /i "%~1"=="bt-returned96" goto returned96
if /i "%~1"=="bt-pack96" goto pack96
if /i "%~1"=="bt-planes96" goto planes96
if /i "%~1"=="bt-ahead96" goto ahead96
if /i "%~1"=="bt-ring95" goto ring95
if /i "%~1"=="bt-combined95" goto combined95
if /i "%~1"=="bt-parallel95" goto parallel95
if /i "%~1"=="bt-prime95" goto prime95
if /i "%~1"=="bt-navi95" goto navi95
if /i "%~1"=="bt-scan95" goto scan95
if /i "%~1"=="bt-queue95" goto queue95
if /i "%~1"=="bt-retry94" goto retry94
if /i "%~1"=="bt-present" goto present
if /i "%~1"=="bt-flow" goto flow
if /i "%~1"=="bt-rear" goto rear
if /i "%~1"=="bt-status" goto status
if /i "%~1"=="bt-guide" goto guide
if /i "%~1"=="bt-rows" goto rows
if /i "%~1"=="bt-uyvy" goto uyvy
if /i "%~1"=="bt-ready" goto ready
if /i "%~1"=="bt" goto pcm
if /i "%~1"=="bt-legacy" goto bt
if /i "%~1"=="bt-idle" goto idle
if /i "%~1"=="bt-pcm" goto pcm
if /i "%~1"=="basic" goto basic
if /i "%~1"=="enhanced" goto enhanced
if /i "%~1"=="reference" goto reference
choice /c 1234Q /m "OASIS 90   [1] Enhanced PC50   [2] Basic   [3] AA USB music   [4] AA BT music + USB guidance (USB 1-1)   [Q] Quit"
if errorlevel 5 exit /b
if errorlevel 4 goto pcm
if errorlevel 3 goto live
if errorlevel 2 goto basic
if errorlevel 1 goto enhanced
exit /b 1
:settings
set "OASIS_SETTINGS_UI=controls"
goto enhanced
:btsettings
set "OASIS_SETTINGS_UI=controls"
goto status
:reference
start "" "%VENV%\pythonw.exe" -B -W ignore tools\oasis90_drive.py reference
exit /b
:enhanced
start "" "%VENV%\pythonw.exe" -B -W ignore tools\oasis90_drive.py enhanced
exit /b
:basic
start "" "%VENV%\pythonw.exe" -B -W ignore tools\oasis90_drive.py basic
exit /b
:media95
set "OASIS_PC52_REAR=media95"
goto queue95
:media96
set "OASIS_PC52_GUIDE=media96"
set "OASIS_PC52_PRESENT=event"
goto status
:returned96
set "OASIS_PC52_GUIDE=returned96"
set "OASIS_PC52_PRESENT=event"
goto status
:pack96
set "OASIS_PC52_PLANES=pack96"
goto ahead96
:planes96
set "OASIS_PC52_PLANES=mf96"
goto ahead96
:ahead96
set "OASIS_PC52_GUIDE=ahead96"
set "OASIS_PC52_PRESENT=event"
goto status
:ring95
set "OASIS_PC52_GUIDE=ring95"
set "OASIS_PC52_PRESENT=event"
goto status
:combined95
set "OASIS_PC52_GUIDE=combined95"
set "OASIS_PC52_PRESENT=event"
goto status
:parallel95
set "OASIS_PC52_SCAN=rejoin95"
goto prime95
:prime95
set "OASIS_PC52_GUIDE=prime95"
set "OASIS_PC52_PRESENT=event"
goto status
:navi95
set "OASIS_PC52_GUIDE=navi95"
set "OASIS_PC52_PRESENT=event"
goto status
:scan95
set "OASIS_PC52_SCAN=worker95"
goto queue95
:queue95
set "OASIS_PC52_GUIDE=ready95"
set "OASIS_PC52_PRESENT=event"
goto status
:retry94
set "OASIS_PC52_GUIDE=retry94"
set "OASIS_PC52_PRESENT=event"
goto status
:present
set "OASIS_PC52_PRESENT=event"
goto flow
:flow
set "OASIS_PC52_GUIDE=pressure94"
goto status
:rear
set "OASIS_PC52_REAR=674"
goto status
:status
start "" "%VENV%\pythonw.exe" -B -W ignore tools\oasis90_drive.py bt-status
exit /b
:guide
start "" "%VENV%\pythonw.exe" -B -W ignore tools\oasis90_drive.py bt-guide
exit /b
:rows
start "" "%VENV%\pythonw.exe" -B -W ignore tools\oasis90_drive.py bt-rows
exit /b
:uyvy
start "" "%VENV%\pythonw.exe" -B -W ignore tools\oasis90_drive.py bt-uyvy
exit /b
:ready
start "" "%VENV%\pythonw.exe" -B -W ignore tools\oasis90_drive.py bt-ready
exit /b
:quick
start "" "%VENV%\pythonw.exe" -B -W ignore tools\oasis90_drive.py bt-fast
exit /b
:pcm
start "" "%VENV%\pythonw.exe" -B -W ignore tools\oasis90_drive.py bt-pcm
exit /b
:idle
start "" "%VENV%\pythonw.exe" -B -W ignore tools\oasis90_drive.py bt-idle
exit /b
:bt
start "" "%VENV%\pythonw.exe" -B -W ignore tools\oasis90_drive.py bt
exit /b
:live
start "" "%VENV%\pythonw.exe" -B -W ignore tools\oasis90_drive.py live
exit /b
:levels
set "PYTHONPATH=%CD%\..\Workspace\astra72\monitor"
start "" "%VENV%\pythonw.exe" -B -s tools\oasis92_levels.py
exit /b
:sound
powershell.exe -NoProfile -NonInteractive -ExecutionPolicy RemoteSigned -File "tools\oasis63_receiver.ps1" -SoundOnly
exit /b
:recover
"%VENV%\python.exe" -B -s tools\oasis92_relink.py --return-once
exit /b %ERRORLEVEL%
