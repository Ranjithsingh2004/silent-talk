#!/bin/bash
# Quick launcher for Linux/macOS

echo "Starting Lip Reading Backend..."
echo ""

# Check if virtual environment exists
if [ ! -f "venv/bin/activate" ]; then
    echo "Virtual environment not found!"
    echo "Please run: python scripts/setup.py"
    exit 1
fi

# Activate virtual environment
source venv/bin/activate

# Run server
echo "Server starting on http://localhost:8000"
echo "Sample client: http://localhost:8000/client/index.html"
echo ""
echo "Press Ctrl+C to stop the server"
echo ""

uvicorn app.main:app --reload --port 8000
