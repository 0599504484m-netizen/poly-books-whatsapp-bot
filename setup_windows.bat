@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
title Poly Books WhatsApp Bot - Setup

echo ==============================================
echo   Poly Books WhatsApp FAQ Bot - Setup
echo ==============================================

where python >nul 2>nul
if errorlevel 1 (
  echo Python was not found. Install Python 3.10 or newer and try again.
  pause
  exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
  echo Creating virtual environment...
  python -m venv .venv
  if errorlevel 1 goto :failed
)

echo Installing requirements...
".venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 goto :failed
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto :failed

if not exist ".env" (
  copy ".env.example" ".env" >nul
  echo Created .env from .env.example.
)

echo.
echo Setup complete.
echo Edit the .env file and add your own Meta credentials before live WhatsApp testing.
echo Then run run_windows.bat.
pause
exit /b 0

:failed
echo.
echo Setup failed. Read the error above and check your Python installation / internet connection.
pause
exit /b 1
