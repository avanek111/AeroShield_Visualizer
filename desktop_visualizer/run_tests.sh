#!/bin/bash

# Get the directory where this script is located
DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" >/dev/null 2>&1 && pwd )"
cd "$DIR"

# Check if virtual environment exists (Linux/Mac uses bin/ instead of Scripts/)
if [ ! -f ".venv/bin/activate" ]; then
    echo "[ERROR] Virtual environment not found."
    echo "Please create it first by running: python3 -m venv .venv"
    exit 1
fi

# Activate the virtual environment and run the tests
echo "Running Unit Tests..."
source .venv/bin/activate
pytest tests/
