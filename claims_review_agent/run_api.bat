@echo off
setlocal enabledelayedexpansion

REM Claims Review Agent API Startup Script for Windows
REM This script activates the conda environment and runs the API

echo.
echo ============================================================
echo     Claims Review Agent - API Startup Script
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

REM Navigate to script directory
cd /d "%~dp0"
echo Working directory: %cd%
echo.

REM Activate conda environment using call
echo Activating conda environment: claims_review_agent
call conda activate claims_review_agent
if %errorlevel% neq 0 (
    echo ERROR: Failed to activate conda environment
    echo Make sure the environment exists by running: conda env list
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
echo Starting FastAPI Server
echo ============================================================
echo Host: 0.0.0.0
echo Port: 8000
echo Environment: development
echo.
echo API will be available at: http://localhost:8000
echo Health check: http://localhost:8000/health
echo API docs: http://localhost:8000/docs
echo Interactive API: http://localhost:8000/redoc
echo.
echo Press CTRL+C to stop the server
echo ============================================================
echo.

REM Run the API with error handling
python run_api.py
if %errorlevel% neq 0 (
    echo.
    echo ERROR: API server failed to start
    echo Exit code: %errorlevel%
    echo.
    pause
    exit /b %errorlevel%
)

pause
