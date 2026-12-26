@echo off
title AI Voice Agent Installer
color 0A
echo ========================================================
echo   AI VOICE AGENT - AUTOMATIC PC INSTALLER
echo ========================================================
echo.

cd /d "%~dp0"
.venv\Scripts\python.exe installer.py

echo.
echo Press any key to exit...
pause >nul
