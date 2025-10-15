#!/bin/bash
# Quick launcher for Streamlit frontend (Linux/macOS)

echo "Starting Lip Reading Streamlit Frontend..."
echo ""

# Check if virtual environment exists
if [ ! -f "venv/bin/activate" ]; then
    echo "Virtual environment not found!"
    echo "Please run: python scripts/setup.py"
    exit 1
fi

# Activate virtual environment
source venv/bin/activate

# Check if backend is running
echo "Checking backend status..."
if ! curl -s http://localhost:8000/health > /dev/null 2>&1; then
    echo ""
    echo "WARNING: Backend is not running!"
    echo "Please start the backend first:"
    echo "  ./run_server.sh"
    echo ""
    echo "Or in another terminal:"
    echo "  uvicorn app.main:app --reload"
    echo ""
    read -p "Press Enter to continue anyway, or Ctrl+C to exit..."
fi

# Run Streamlit
echo ""
echo "Streamlit frontend starting..."
echo ""
echo "The app will open in your browser automatically."
echo "To stop: Press Ctrl+C in this window"
echo ""

streamlit run streamlit_app.py
