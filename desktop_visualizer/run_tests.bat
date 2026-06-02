@echo off
REM Get the directory where this script is located
cd /d "%~dp0"

REM Check if virtual environment exists
if not exist ".venv\Scripts\activate" (
    echo [ERROR] Virtual environment not found.
    echo Please create it first by running: python -m venv .venv
    pause
    exit /b 1
)

REM Activate the virtual environment and run the tests
echo Running Unit Tests...
call .venv\Scripts\activate
pytest tests/

pause
