@echo off
REM Quick launcher for Windows

echo Starting Lip Reading Backend...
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

REM Run server
echo Server starting on http://localhost:8000
echo Sample client: http://localhost:8000/client/index.html
echo.
echo Press Ctrl+C to stop the server
echo.

uvicorn app.main:app --reload --port 8000
