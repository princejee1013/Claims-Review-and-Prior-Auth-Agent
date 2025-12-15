@echo off
setlocal enabledelayedexpansion

REM Claims Review Agent UI Startup Script for Windows
REM This script activates the conda environment and runs Streamlit

echo.
echo ============================================================
echo     Claims Review Agent - UI Startup Script
echo ============================================================
echo.

REM Check if conda is available
where conda >nul 2>nul
if %errorlevel% neq 0 (
    echo ERROR: Conda is not installed or not in PATH
    echo Please install Miniconda or Anaconda
    echo.
    pause
    exit /b 1
)

REM Navigate to project directory
cd /d "%~dp0"
echo Working directory: %cd%
echo.

REM Activate conda environment
echo Activating conda environment: claims_review_agent
call conda activate claims_review_agent
if %errorlevel% neq 0 (
    echo ERROR: Failed to activate conda environment
    echo Make sure the environment exists: conda env list
    echo.
    pause
    exit /b 1
)

echo.
echo Environment activated!
echo Python executable:
python --version
echo.

REM Display startup information
echo ============================================================
echo Starting Streamlit Application
echo ============================================================
echo.
echo UI will be available at: http://localhost:8501
echo.
echo Make sure the API is running on localhost:8000
echo (Run run_api.bat in another terminal first)
echo.
echo Press CTRL+C to stop the UI
echo ============================================================
echo.

REM Run Streamlit with error handling
streamlit run ui/app.py
if %errorlevel% neq 0 (
    echo.
    echo ERROR: Streamlit application failed to start
    echo Exit code: %errorlevel%
    echo.
    pause
    exit /b %errorlevel%
)

pause
