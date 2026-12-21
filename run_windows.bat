@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
title Poly Books WhatsApp Bot - Local Server

if not exist ".venv\Scripts\python.exe" (
  echo Run setup_windows.bat first.
  pause
  exit /b 1
)

echo Starting FastAPI on http://127.0.0.1:8000
echo Open /docs for API documentation.
echo Keep this window open while testing. Press Ctrl+C to stop.
echo.
".venv\Scripts\python.exe" -m uvicorn app:app --host 127.0.0.1 --port 8000
pause
