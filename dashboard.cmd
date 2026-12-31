@echo off
setlocal
cd /d "%~dp0"
echo Closing this window stops the live dashboard.
for %%P in (python.exe) do set "interpreter=%%~$PATH:P"
if exist "%LOCALAPPDATA%\Python\bin\python.exe" set "interpreter=%LOCALAPPDATA%\Python\bin\python.exe"
if defined interpreter (
    "%interpreter%" -B _manager/dashboard.py
) else (
    py -3 -B _manager/dashboard.py
)
if errorlevel 1 pause
