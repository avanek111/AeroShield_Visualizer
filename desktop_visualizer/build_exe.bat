@echo off
setlocal enabledelayedexpansion

cd /d "%~dp0"

REM Activate virtual environment if it exists to ensure dearpygui, pyserial, etc. are reachable
if exist ".venv\Scripts\activate.bat" (
    call ".venv\Scripts\activate.bat"
) else if exist ".venv\Scripts\activate" (
    call ".venv\Scripts\activate"
) else (
    echo [WARNING] Virtual environment not found at .venv. Building using system Python.
)

echo ========================================================
echo Building AeroPlan Desktop Visualizer (Windows)
echo ========================================================

echo [1/3] Installing/Upgrading PyInstaller...
python -m pip install pyinstaller

echo [2/3] Cleaning up old builds...
if exist "build" rmdir /s /q build
if exist "dist" rmdir /s /q dist
if exist "AeroPlan_Visualizer.spec" del AeroPlan_Visualizer.spec

echo [3/3] Running PyInstaller...
:: Using --onefile mode to create a single standalone executable for easy distribution.
python -m PyInstaller --name "AeroPlan_Visualizer" -y ^
  --paths "src" ^
  --onefile ^
  --console ^
  --add-data "assets;assets" ^
  --add-data "config;config" ^
  --icon NONE ^
  --log-level ERROR ^
  main.py

echo ========================================================
echo Build Complete! 
echo The compiled application is available inside the 'dist' folder.
echo ========================================================
