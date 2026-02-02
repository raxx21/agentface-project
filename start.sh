#!/bin/bash

# AgentFace Quick Start Script
# Sets up the development environment

set -e

echo "🎭 AgentFace Quick Start"
echo "========================"
echo ""

# Check Python version
python_version=$(python3 --version 2>&1 | cut -d' ' -f2 | cut -d'.' -f1,2)
required_version="3.10"

echo "Checking Python version..."
if [ "$(printf '%s\n' "$required_version" "$python_version" | sort -V | head -n1)" = "$required_version" ]; then 
    echo "✅ Python $python_version found"
else
    echo "❌ Python 3.10+ required, found $python_version"
    exit 1
fi

# Create virtual environment
echo ""
echo "Creating virtual environment..."
if [ ! -d "venv" ]; then
    python3 -m venv venv
    echo "✅ Virtual environment created"
else
    echo "⚠️  Virtual environment already exists"
fi

# Activate virtual environment
source venv/bin/activate

# Install dependencies
echo ""
echo "Installing dependencies..."
cd backend
pip install --upgrade pip -q
pip install -r requirements.txt -q
echo "✅ Dependencies installed"

# Create .env if it doesn't exist
if [ ! -f ".env" ]; then
    echo ""
    echo "Creating .env file..."
    cp .env.example .env
    echo "✅ .env created from template"
    echo "⚠️  Please edit .env with your API keys"
else
    echo "⚠️  .env already exists"
fi

# Run the API
echo ""
echo "========================"
echo "🚀 Starting AgentFace API"
echo "========================"
echo ""
echo "API will be available at:"
echo "  • http://localhost:8000"
echo "  • Docs: http://localhost:8000/docs"
echo ""
echo "To test, run in another terminal:"
echo "  python test_client.py"
echo ""
echo "Press Ctrl+C to stop"
echo ""

uvicorn main:app --reload --port 8000
