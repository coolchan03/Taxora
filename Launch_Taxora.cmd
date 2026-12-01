@echo off
setlocal
cd /d "%~dp0"
if /I not "%~d0"=="P:" (
  echo Taxora source and workspaces must remain on P:.
  pause
  exit /b 1
)
if not exist ".artifacts\temp" mkdir ".artifacts\temp"
set "TEMP=%~dp0.artifacts\temp"
set "TMP=%~dp0.artifacts\temp"
set "PYTHONDONTWRITEBYTECODE=1"
python -B -m taxora %*
if errorlevel 1 pause
endlocal
