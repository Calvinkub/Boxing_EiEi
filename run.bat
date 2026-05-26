@echo off
setlocal

echo ============================================
echo  Fitness Boss Battle - Launcher
echo ============================================
echo.

:: Check if conda is available
where conda >nul 2>&1
if errorlevel 1 (
    echo [ERROR] conda not found in PATH.
    echo Please open Anaconda Prompt and run this script from there,
    echo or run: conda init cmd.exe
    pause
    exit /b 1
)

:: Check if boxingml env exists
conda env list | findstr /C:"boxingml" >nul 2>&1
if errorlevel 1 (
    echo [INFO] Creating boxingml environment for the first time...
    echo This will take 2-3 minutes. Please wait.
    echo.
    conda env create -f environment.yml
    if errorlevel 1 (
        echo [ERROR] Failed to create environment.
        pause
        exit /b 1
    )
    echo.
    echo [OK] Environment created.
) else (
    echo [INFO] Updating boxingml environment...
    conda env update -f environment.yml --prune -q
    echo [OK] Environment up to date.
)

echo.
echo [INFO] Starting Fitness Boss Battle...
echo.

:: Change to the directory where this bat file lives
cd /d "%~dp0"

:: Run launcher using the boxingml env's python directly
echo [INFO] Starting game...
set PYTHON=%USERPROFILE%\miniconda3\envs\boxingml\python.exe
if not exist "%PYTHON%" (
    set PYTHON=%USERPROFILE%\anaconda3\envs\boxingml\python.exe
)
if not exist "%PYTHON%" (
    echo [ERROR] Cannot find boxingml python.exe
    pause
    exit /b 1
)
"%PYTHON%" run.py
if errorlevel 1 (
    echo.
    echo [ERROR] Something went wrong. Check the output above.
    pause
    exit /b 1
)

endlocal
