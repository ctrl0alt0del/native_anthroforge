@echo off
setlocal
set "af_manager=%~dp0tools\branch_manager.py"
set "af_python=%~dp0.venv\Scripts\pythonw.exe"
if exist "%af_python%" goto launch
for /f "usebackq delims=" %%G in (`git -C "%~dp0." rev-parse --path-format^=absolute --git-common-dir`) do set "af_git=%%G"
set "af_python=%af_git%\..\.venv\Scripts\pythonw.exe"
if exist "%af_python%" goto launch
echo The AnthroForge desktop environment is missing. Run tools\setup.ps1 first.
pause
exit /b 1
:launch
start "" "%af_python%" "%af_manager%"
