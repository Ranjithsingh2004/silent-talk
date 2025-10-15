@echo off
REM Quick launcher for Streamlit frontend (Windows)

echo Starting Lip Reading Streamlit Frontend...
echo.

REM Check if virtual environment exists
if not exist "venv\Scripts\activate.bat" (
    echo Virtual environment not found!
    echo Please run: python scripts/setup.py
    pause
    exit /b 1
)

REM Activate virtual environment
call venv\Scripts\activate.bat

REM Check if backend is running
echo Checking backend status...
curl -s http://localhost:8000/health >nul 2>&1
if errorlevel 1 (
    echo.
    echo WARNING: Backend is not running!
    echo Please start the backend first:
    echo   run_server.bat
    echo.
    echo Or in another terminal:
    echo   uvicorn app.main:app --reload
    echo.
    pause
)

REM Run Streamlit
echo.
echo Streamlit frontend starting...
echo.
echo The app will open in your browser automatically.
echo To stop: Press Ctrl+C in this window
echo.

streamlit run streamlit_app.py
