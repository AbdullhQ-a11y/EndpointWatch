@echo off
setlocal
cd /d "%~dp0"


echo Starting EndpointWatch dashboard...
py -3 -V >nul 2>&1
if not errorlevel 1 (
  py -3 server.py
  goto done
)
python -V >nul 2>&1
if not errorlevel 1 (
  python server.py
  goto done
)
for /f "delims=" %%P in ('powershell -NoProfile -Command "(Get-AppxPackage OpenAI.CodexPrimaryRuntime* | Select-Object -First 1).InstallLocation"') do (
  if exist "%%P\dependencies\python\python.exe" (
    "%%P\dependencies\python\python.exe" server.py
    goto done
  )
)
echo Install Python 3.10 or newer from python.org and enable PATH.
:done
pause

