@echo off
setlocal enabledelayedexpansion

REM Get the directory where this script is located
cd /d "%~dp0"

REM Check and activate virtual environment if it exists
if exist ".venv\Scripts\activate.bat" (
    call ".venv\Scripts\activate.bat"
) else if exist ".venv\Scripts\activate" (
    call ".venv\Scripts\activate"
) else (
    echo [WARNING] Virtual environment not found at .venv. Relying on global/system Python environment.
)

REM Run the application
echo Starting Arduino Visualizer...

REM Python parses all arguments automatically. Wait until completion.
python main.py %*

pause
