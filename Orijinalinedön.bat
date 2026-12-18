@echo off
setlocal EnableExtensions
chcp 65001 >nul
set "PYTHONUTF8=1"
title Google Antigravity - Orijinaline Don

call :FindPython
if not defined PY_EXE (
    echo [HATA] Bilgisayarda calisan bir Python 3 bulunamadi.
    echo Lutfen Python 3 yukleyin veya Antigravity kurulumunu kontrol edin.
    echo.
    pause
    exit /b 1
)

"%PY_EXE%" "%~dp0patcher.py" restore %*
set "ERR=%ERRORLEVEL%"

echo.
pause
exit /b %ERR%

:FindPython
set "PY_EXE="
for /f "delims=" %%P in ('where python 2^>nul') do (
    "%%P" -c "import sys; sys.exit(0 if sys.version_info[0]==3 else 1)" >nul 2>&1
    if not errorlevel 1 (
        set "PY_EXE=%%P"
        goto :eof
    )
)
for %%P in (
    "%LOCALAPPDATA%\Programs\Python\Python313\python.exe"
    "%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
    "%LOCALAPPDATA%\Programs\Python\Python311\python.exe"
) do (
    if exist %%P (
        set "PY_EXE=%%~P"
        goto :eof
    )
)
for /d %%D in ("%LOCALAPPDATA%\Antigravity\python\*") do (
    if exist "%%D\python.exe" (
        set "PY_EXE=%%D\python.exe"
        goto :eof
    )
)
goto :eof
