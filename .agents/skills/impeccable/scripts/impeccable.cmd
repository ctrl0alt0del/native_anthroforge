@echo off
setlocal
if not defined CODEX_HOME set "CODEX_HOME=%USERPROFILE%\.codex"
set "launcher=%CODEX_HOME%\skills\impeccable\scripts\impeccable.cmd"
if not exist "%launcher%" (
  echo Install the Impeccable skill in Codex to run design checks. 1>&2
  exit /b 1
)
call "%launcher%" %*
exit /b %errorlevel%
