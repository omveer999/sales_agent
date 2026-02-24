#!/bin/bash
set -e

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"

# Load nvm if available (ensures correct Node.js version)
export NVM_DIR="${NVM_DIR:-$HOME/.nvm}"
# shellcheck disable=SC1091
[ -s "$NVM_DIR/nvm.sh" ] && . "$NVM_DIR/nvm.sh"

# Vite requires Node.js 20.19+ or 22.12+
if command -v nvm &>/dev/null; then
    nvm use 22 2>/dev/null || nvm use 20 2>/dev/null || true
fi
NODE_VER=$(node -v 2>/dev/null || echo "none")
echo "  Node.js version: $NODE_VER"
PID_DIR="$PROJECT_DIR/.pids"
LOG_DIR="$PROJECT_DIR/.logs"
mkdir -p "$PID_DIR" "$LOG_DIR"

echo "========================================="
echo "  LeadForge AI — Starting Services"
echo "========================================="

# ---- 1. Check MySQL ----
echo ""
echo "[1/5] Checking MySQL on localhost:3306..."
if mysql -u root -e "SELECT 1" &>/dev/null; then
    echo "  ✓ MySQL is running"
else
    echo "  ✗ MySQL is NOT reachable at root@localhost:3306"
    echo "    Please start MySQL first, then re-run this script."
    exit 1
fi

# ---- 2. Create database if not exists ----
echo ""
echo "[2/5] Ensuring 'leadforge' database exists..."
mysql -u root -e "CREATE DATABASE IF NOT EXISTS leadforge CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
echo "  ✓ Database ready"

# ---- 3. Check Redis ----
echo ""
echo "[3/5] Checking Redis on localhost:6379..."
if redis-cli ping 2>/dev/null | grep -q PONG; then
    echo "  ✓ Redis is running"
else
    echo "  ✗ Redis is NOT reachable at localhost:6379"
    echo "    Please start Redis first, then re-run this script."
    exit 1
fi

# ---- 4. Backend setup + start ----
echo ""
echo "[4/5] Starting backend (FastAPI)..."

cd "$PROJECT_DIR/backend"

# Create virtualenv if needed
VENV_DIR="$PROJECT_DIR/backend/venv"
if [ ! -d "$VENV_DIR" ]; then
    echo "  Creating Python virtual environment..."
    python3 -m venv "$VENV_DIR"
fi

# shellcheck disable=SC1091
source "$VENV_DIR/bin/activate"

# Install/upgrade deps
pip install -q -r requirements.txt 2>&1 | tail -1

# Run Alembic migrations
echo "  Running database migrations..."
# Generate initial migration if no version files exist (ignoring .gitkeep)
VERSIONS_COUNT=$(find alembic/versions -name '*.py' 2>/dev/null | wc -l | tr -d ' ')
if [ "$VERSIONS_COUNT" = "0" ]; then
    echo "  No migration files found — generating initial migration..."
    alembic revision --autogenerate -m "initial" 2>&1 | tail -3
fi
alembic upgrade head
echo "  ✓ Database migrated"

# Start uvicorn in background
echo "  Starting uvicorn on http://localhost:8000 ..."
nohup uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload \
    > "$LOG_DIR/backend.log" 2>&1 &
echo $! > "$PID_DIR/backend.pid"
echo "  ✓ Backend started (PID $(cat "$PID_DIR/backend.pid"))"

deactivate

# ---- 5. Frontend start ----
echo ""
echo "[5/5] Starting frontend (React + Vite)..."

cd "$PROJECT_DIR/frontend"

# Install npm deps if needed
if [ ! -d "node_modules" ]; then
    echo "  Installing npm dependencies..."
    npm install --silent 2>&1 | tail -1
fi

nohup npm run dev -- --host 0.0.0.0 \
    > "$LOG_DIR/frontend.log" 2>&1 &
echo $! > "$PID_DIR/frontend.pid"
echo "  ✓ Frontend started (PID $(cat "$PID_DIR/frontend.pid"))"

# ---- Done ----
echo ""
echo "========================================="
echo "  All services started!"
echo "========================================="
echo ""
echo "  Frontend  →  http://localhost:5173"
echo "  Backend   →  http://localhost:8000"
echo "  API Docs  →  http://localhost:8000/docs"
echo ""
echo "  Logs:  $LOG_DIR/"
echo "  Stop:  ./stop.sh"
echo "========================================="
