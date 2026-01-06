#!/bin/bash

echo "========================================"
echo "Network Monitoring System - Quick Start"
echo "========================================"
echo ""

echo "Checking Python installation..."
if command -v python3 &> /dev/null; then
    PYTHON_CMD="python3"
elif command -v python &> /dev/null; then
    PYTHON_CMD="python"
else
    echo "ERROR: Python is not installed"
    echo "Please install Python 3.7 or higher"
    exit 1
fi

echo "Using: $PYTHON_CMD"
$PYTHON_CMD --version

echo ""
echo "Installing dependencies..."
$PYTHON_CMD -m pip install --upgrade pip > /dev/null 2>&1
$PYTHON_CMD -m pip install -r requirements.txt
if [ $? -ne 0 ]; then
    echo "ERROR: Failed to install dependencies"
    exit 1
fi

echo ""
echo "Starting Network Monitoring System..."
echo ""
echo "Dashboard will be available at: http://localhost:5000"
echo "Press Ctrl+C to stop the server"
echo ""

cd backend

if [ "$(uname)" = "Linux" ] && [ "$EUID" -ne 0 ]; then
    echo ""
    echo "Tip: ICMP ping may require sudo/root privileges on Linux."
    echo "If you encounter permission issues, rerun the server with: sudo $PYTHON_CMD app.py"
    echo ""
fi

$PYTHON_CMD app.py
