#!/bin/bash

# MSO Data RAG - Service Startup Script
# Starts Docker containers and displays service URLs

set -e

echo ""
echo "╔════════════════════════════════════════════════════════════════════════════════╗"
echo "║          🚀 MSO DATA RAG - Starting Services                                  ║"
echo "╚════════════════════════════════════════════════════════════════════════════════╝"
echo ""

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker is not running. Please start Docker and try again."
    exit 1
fi

# Stop existing containers
echo "🛑 Stopping existing containers (if any)..."
docker-compose down 2>/dev/null || true

# Start services
echo ""
echo "📦 Starting services..."
docker-compose up -d

# Wait for services to be ready
echo ""
echo "⏳ Waiting for services to start..."
sleep 5

# Check container status
echo ""
echo "🔍 Checking container status..."
docker-compose ps

# Wait for PostgreSQL
echo ""
echo "⏳ Waiting for PostgreSQL to be healthy..."
for i in {1..30}; do
    if docker-compose exec -T postgres pg_isready -U mso_user -d mso_data > /dev/null 2>&1; then
        echo "✅ PostgreSQL is ready!"
        break
    fi
    echo "   Attempt $i/30..."
    sleep 1
done

# Wait for PGAdmin
echo ""
echo "⏳ Waiting for PGAdmin to be healthy..."
for i in {1..30}; do
    if docker-compose exec -T pgadmin wget --spider -q http://localhost:80/misc/ping > /dev/null 2>&1; then
        echo "✅ PGAdmin is ready!"
        break
    fi
    echo "   Attempt $i/30..."
    sleep 1
done

# Display service information
echo ""
echo "╔════════════════════════════════════════════════════════════════════════════════╗"
echo "║          ✅ Services Started Successfully!                                    ║"
echo "╚════════════════════════════════════════════════════════════════════════════════╝"
echo ""
echo "📊 DATABASE (PostgreSQL + pgvector)"
echo "   └─ Host: localhost"
echo "   └─ Port: 5432"
echo "   └─ Database: mso_data"
echo "   └─ Username: mso_user"
echo "   └─ Password: mso_password"
echo "   └─ Connection: postgresql://mso_user:mso_password@localhost:5432/mso_data"
echo ""
echo "🖥️  PGADMIN (Database UI)"
echo "   └─ URL: http://localhost:5050"
echo "   └─ Email: admin@example.com"
echo "   └─ Password: admin"
echo "   └─ ℹ️  Use to browse database, run queries, view tables"
echo ""
echo "🔍 PYTHON SCRIPTS"
echo "   └─ Activate: source .venv/bin/activate"
echo "   └─ Test DB: python test_db_connection.py"
echo "   └─ View Data: python view_data.py"
echo ""
echo "🕷️  WEB SCRAPER"
echo "   └─ Test: scrapy crawl missoula_county -s CLOSESPIDER_PAGECOUNT=5"
echo "   └─ Full: scrapy crawl missoula_county"
echo "   └─ See: SCRAPER_GUIDE.md for more options"
echo ""
echo "📖 DOCUMENTATION"
echo "   └─ Main: README.md"
echo "   └─ Scraper: SCRAPER_GUIDE.md"
echo "   └─ Plan: IMPLEMENTATION_PLAN.md"
echo ""
echo "📝 NEXT STEPS"
echo "   1. Open browser: http://localhost:5050"
echo "   2. Login with admin@example.com / admin"
echo "   3. Right-click 'servers' → Create → Server"
echo "   4. Name: 'mso_data'"
echo "   5. Tab 'Connection':"
echo "      - Host: postgres"
echo "      - Port: 5432"
echo "      - Username: mso_user"
echo "      - Password: mso_password"
echo "   6. Click 'Save'"
echo ""
echo "💡 TIPS"
echo "   - Keep this terminal open while working"
echo "   - Use another terminal for Python/Scrapy commands"
echo "   - Run 'docker-compose logs' to see service logs"
echo "   - Run 'docker-compose down' to stop services"
echo ""
echo "🔗 USEFUL COMMANDS"
echo "   docker-compose ps              # Show running containers"
echo "   docker-compose logs postgres   # View PostgreSQL logs"
echo "   docker-compose logs pgadmin    # View PGAdmin logs"
echo "   docker-compose down            # Stop all services"
echo ""
echo "╔════════════════════════════════════════════════════════════════════════════════╗"
echo "║  Services are running! Open http://localhost:5050 in your browser.           ║"
echo "╚════════════════════════════════════════════════════════════════════════════════╝"
echo ""
