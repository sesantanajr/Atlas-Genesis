@echo off
setlocal
pushd "%~dp0" || exit /b 1
set "PYTHONUTF8=1"
set "PYTHONDONTWRITEBYTECODE=1"
echo Atlas Genesis - simulacao local com dados ficticios.
echo Abra a URL exibida no navegador. Enter avanca. restart reinicia. quit encerra.
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -m examples.monitor_lab --port 0
) else (
  where.exe py.exe >nul 2>nul
  if errorlevel 1 (
    python.exe -m examples.monitor_lab --port 0
  ) else (
    py.exe -3 -m examples.monitor_lab --port 0
  )
)
set "RESULT=%ERRORLEVEL%"
popd
if not "%RESULT%"=="0" pause
exit /b %RESULT%
