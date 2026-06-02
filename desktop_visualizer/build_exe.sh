#!/bin/bash
# Move to the script's directory
cd "$(dirname "$0")"

# Activate virtual environment if it exists (for linux/mac .venv paths)
if [ -f ".venv/bin/activate" ]; then
    source .venv/bin/activate
else
    echo "[WARNING] Virtual environment not found at .venv. Building using system Python."
fi

echo "========================================================"
echo "Building AeroPlan Desktop Visualizer (Mac/Linux)"
echo "========================================================"

echo "[1/3] Installing/Upgrading PyInstaller..."
python -m pip install pyinstaller

echo "[2/3] Cleaning up old builds..."
rm -rf build/ dist/ AeroPlan_Visualizer.spec

echo "[3/3] Running PyInstaller..."
# Using --onefile mode and --console to match Windows architecture.
# Important: On *nix, the separator for add-data is a colon ':'
python -m PyInstaller --name "AeroPlan_Visualizer" -y \
  --paths "src" \
  --onefile \
  --console \
  --add-data "assets:assets" \
  --add-data "config:config" \
  --log-level ERROR \
  main.py

echo "========================================================"
echo "Build Complete!"
echo "The compiled application is available inside the 'dist' folder."
echo "========================================================"
