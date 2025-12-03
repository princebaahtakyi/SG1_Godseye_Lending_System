#!/bin/bash

echo "-----------------------------------------"
echo "      SG1 • Startup Script"
echo "-----------------------------------------"

# 1. Move into infra folder
echo "👉 Moving into infra/"
cd "$(dirname "$0")/infra" || exit 1

# 2. Start all services (build + detach)
echo "👉 Starting Docker services..."
docker compose up --build -d

# 3. Show running services
echo "👉 Checking running services..."
docker compose ps

# 4. Apply Django migrations (admin container)
echo "👉 Applying Django migrations..."
docker compose exec admin python manage.py migrate

# 5. Done
echo "-----------------------------------------"
echo "   SG1 is now running!"
echo "-----------------------------------------"
echo "🌐 Streamlit UI:    http://localhost:8501"
echo "🐍 FastAPI:         http://localhost:8000/docs"
echo "🗄️ Django Admin:    http://localhost:8001"
echo "-----------------------------------------"