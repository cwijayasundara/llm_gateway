#!/bin/bash
# Setup script for LLM Gateway

set -e

echo "🚀 Setting up LLM Gateway..."

# Check if .env exists
if [ ! -f .env ]; then
    echo "📝 Creating .env file from .env.example..."
    cp .env.example .env
    echo "✅ .env created. Please update it with your API keys."
else
    echo "✅ .env already exists"
fi

# Check if virtual environment exists
if [ ! -d ".venv" ]; then
    echo "🐍 Creating virtual environment..."
    python3 -m venv .venv
    echo "✅ Virtual environment created"
fi

# Activate virtual environment
echo "🔄 Activating virtual environment..."
source .venv/bin/activate

# Install dependencies
echo "📦 Installing dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

# Start Docker services
echo "🐳 Starting Docker services (PostgreSQL, Redis, Jaeger, Prometheus, Grafana)..."
docker-compose up -d postgres redis jaeger prometheus grafana

# Wait for PostgreSQL to be ready
echo "⏳ Waiting for PostgreSQL to be ready..."
sleep 5

# Run migrations
echo "🔄 Running database migrations..."
alembic upgrade head

# Create admin key
echo "🔑 Creating admin API key..."
python scripts/create_admin_key.py

echo ""
echo "✨ Setup complete!"
echo ""
echo "📚 Next steps:"
echo "  1. Update .env with your LLM provider API keys"
echo "  2. Start the gateway: uvicorn app.main:app --reload"
echo "  3. Visit http://localhost:8000/docs for API documentation"
echo ""
echo "🔍 Observability:"
echo "  - Jaeger UI: http://localhost:16686"
echo "  - Prometheus: http://localhost:9090"
echo "  - Grafana: http://localhost:3000 (admin/admin)"
echo ""
