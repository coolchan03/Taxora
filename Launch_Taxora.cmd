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
for /f "delims=" %%V in ('python -B -c "from taxora.__version__ import __version__ as v; print(v)"') do set "TAXORA_VERSION=%%V"
python -B -m taxora %*
if errorlevel 1 pause
endlocal
