
#!/bin/bash

# Agentic RAG System Startup Script

# Color definitions
GREEN='\033[0;32m'
BLUE='\033[0;34m'
RED='\033[0;31m'
NC='\033[0m'

echo -e "${BLUE}🚀 Starting Agentic RAG System...${NC}"

# Check for .env file
if [ ! -f .env ]; then
    echo -e "${RED}❌ .env file not found!${NC}"
    echo "Please create a .env file with your API keys."
    echo "Example: cp .env.example .env"
    exit 1
fi

# Check for Docker
if ! command -v docker &> /dev/null; then
    echo -e "${RED}❌ Docker is not installed or not in PATH.${NC}"
    exit 1
fi

echo -e "${BLUE}📦 Building and starting services with Docker Compose...${NC}"

# Stop existing containers
docker compose down

# Start new build
if docker compose build --no-cache && docker compose up -d; then
    echo -e "${GREEN}✅ System started successfully!${NC}"
    echo -e "\n🔍 Service Status:"
    docker compose ps
    
    echo -e "\n🌐 Endpoints:"
    echo -e "   - Gateway API: http://localhost:8000"
    echo -e "   - API Docs:    http://localhost:8000/docs"
    
    echo -e "\n📜 Logs (tailing gateway):"
    docker compose logs -f gateway
else
    echo -e "${RED}❌ Failed to start system.${NC}"
    exit 1
fi
