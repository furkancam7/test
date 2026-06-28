@echo off
REM Single command to race all three bots in hard mode, side by side.
REM Double-click this file, or run:  race.bat            (hard, 60s)
REM                                  race.bat --seconds 30
REM                                  race.bat --difficulty normal
chcp 65001 >nul
set PYTHONIOENCODING=utf-8
cd /d "%~dp0"
python race.py %*
