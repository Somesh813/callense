@echo off
title Callense TRIAL - keep this window open
cd /d "%~dp0"
if not exist "trial\inbox" mkdir "trial\inbox"
start "" explorer "%~dp0trial\inbox"
".venv\Scripts\python.exe" -m callense.trial
echo.
echo Callense trial has stopped. Press any key to close this window.
pause >nul
