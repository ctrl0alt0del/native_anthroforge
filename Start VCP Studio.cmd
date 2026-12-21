@echo off
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\experiments\inflation_base\editor\start.ps1" %*
if errorlevel 1 pause
