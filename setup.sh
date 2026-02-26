#!/bin/bash

# Setup script for MSO Data RAG project
# Creates virtual environment and installs dependencies

set -e

echo "🚀 Setting up MSO Data RAG project..."
echo "======================================"

# Create virtual environment
if [ ! -d ".venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv .venv
    echo "✅ Virtual environment created"
else
    echo "✅ Virtual environment already exists"
fi

# Activate virtual environment
echo "🔌 Activating virtual environment..."
source .venv/bin/activate

# Upgrade pip
echo "📥 Upgrading pip..."
pip install --upgrade pip setuptools wheel > /dev/null

# Install requirements
echo "📚 Installing dependencies..."
pip install -r requirements.txt

echo ""
echo "======================================"
echo "✅ Setup complete!"
echo ""
echo "📝 Next steps:"
echo "   1. Activate venv: source venv/bin/activate"
echo "   2. Test database: python test_db_connection.py"
echo "   3. Start Phase 2: Create web scraper"
echo ""
