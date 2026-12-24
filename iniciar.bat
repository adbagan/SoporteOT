@echo off
chcp 65001 >nul
title Tickets - no cierres esta ventana
cd /d "%~dp0"
start "" /b cmd /c "timeout /t 2 >nul & start http://localhost:3100"
node servidor.js
pause
