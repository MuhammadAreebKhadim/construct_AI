#!/bin/bash

echo ""
echo "================================================================"
echo "  ConstructAI PPE Detection - Web Preview"
echo "================================================================"
echo ""

cd "$(dirname "$0")"

echo "Checking Python virtual environment..."
if [ -f "../.venv/bin/activate" ]; then
    source ../.venv/bin/activate
    echo "Virtual environment activated!"
elif [ -f ".venv/bin/activate" ]; then
    source .venv/bin/activate
    echo "Virtual environment activated!"
else
    echo "Warning: Virtual environment not found"
    echo "Using system Python..."
fi

echo ""
echo "Checking model weights..."
if [ -d "models/construction-site-safety-hazards" ]; then
    echo "Model weights found! ✓"
else
    echo "Model weights NOT found!"
    echo ""
    echo "Downloading model weights now..."
    python download_model.py
    if [ $? -ne 0 ]; then
        echo ""
        echo "ERROR: Failed to download model weights"
        echo "Please check your internet connection and try again."
        exit 1
    fi
fi

echo ""
echo "================================================================"
echo "  Starting Web Preview Server..."
echo "================================================================"
echo ""
echo "  Open your browser and navigate to:"
echo "  http://localhost:8001"
echo ""
echo "  Press Ctrl+C to stop the server"
echo "================================================================"
echo ""

python preview_web.py
