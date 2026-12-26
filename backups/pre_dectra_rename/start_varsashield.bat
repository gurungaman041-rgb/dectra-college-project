@echo off
title VARSA Shield AI Server
cd /d "%~dp0"

echo ============================================================
echo   Starting VARSA Shield AI Platform...
echo ============================================================

set "PYTHON_EXE="

:: 1. Prioritize direct Python 3.14 installation where dependencies are installed
if exist "%LOCALAPPDATA%\Programs\Python\Python314\python.exe" (
    set "PYTHON_EXE=%LOCALAPPDATA%\Programs\Python\Python314\python.exe"
) else if exist "C:\Python314\python.exe" (
    set "PYTHON_EXE=C:\Python314\python.exe"
) else if exist "C:\Program Files\Python314\python.exe" (
    set "PYTHON_EXE=C:\Program Files\Python314\python.exe"
) else (
    :: Fallback to PATH python
    set "PYTHON_EXE=python"
)

echo Using Python: %PYTHON_EXE%
echo.

"%PYTHON_EXE%" run.py

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo ============================================================
    echo   Server exited with error code: %ERRORLEVEL%
    echo ============================================================
    pause
)
