#!/bin/bash

# Get the directory where this script is located
DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" >/dev/null 2>&1 && pwd )"
cd "$DIR"

# Check and activate virtual environment if it exists (Linux/Mac)
if [ -f ".venv/bin/activate" ]; then
    source .venv/bin/activate
else
    echo "[WARNING] Virtual environment not found at .venv. Relying on global/system Python environment."
fi

# Run the application
echo "Starting Arduino Visualizer..."

# Pass all incoming CLI arguments seamlessly back to Python
python3 main.py "$@"
