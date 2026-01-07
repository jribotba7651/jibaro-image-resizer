@echo off
echo ========================================
echo Jibaro Background Remover
echo ========================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.8+ from https://www.python.org/
    pause
    exit /b 1
)

REM Check if dependencies are installed
python -c "import rembg" >nul 2>&1
if errorlevel 1 (
    echo Installing dependencies...
    echo This may take a few minutes on first run.
    echo.
    pip install -r requirements.txt
    if errorlevel 1 (
        echo.
        echo ERROR: Failed to install dependencies
        pause
        exit /b 1
    )
    echo.
    echo Dependencies installed successfully!
    echo.
)

echo Starting Jibaro Background Remover...
echo.
python bg_remover.py

if errorlevel 1 (
    echo.
    echo ERROR: Application crashed
    pause
)
