#!/bin/bash

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
PID_DIR="$PROJECT_DIR/.pids"

echo "========================================="
echo "  LeadForge AI — Stopping Services"
echo "========================================="

stopped=0

# Stop backend
if [ -f "$PID_DIR/backend.pid" ]; then
    PID=$(cat "$PID_DIR/backend.pid")
    if kill -0 "$PID" 2>/dev/null; then
        echo "  Stopping backend (PID $PID)..."
        kill "$PID" 2>/dev/null
        # Also kill any child uvicorn processes
        pkill -f "uvicorn app.main:app" 2>/dev/null || true
        echo "  ✓ Backend stopped"
        stopped=$((stopped + 1))
    else
        echo "  Backend not running (stale PID $PID)"
    fi
    rm -f "$PID_DIR/backend.pid"
else
    # Try to kill by name anyway
    if pkill -f "uvicorn app.main:app" 2>/dev/null; then
        echo "  ✓ Backend stopped (found by process name)"
        stopped=$((stopped + 1))
    else
        echo "  Backend not running"
    fi
fi

# Stop frontend
if [ -f "$PID_DIR/frontend.pid" ]; then
    PID=$(cat "$PID_DIR/frontend.pid")
    if kill -0 "$PID" 2>/dev/null; then
        echo "  Stopping frontend (PID $PID)..."
        kill "$PID" 2>/dev/null
        # Also kill vite dev server children
        pkill -f "vite" 2>/dev/null || true
        echo "  ✓ Frontend stopped"
        stopped=$((stopped + 1))
    else
        echo "  Frontend not running (stale PID $PID)"
    fi
    rm -f "$PID_DIR/frontend.pid"
else
    if pkill -f "vite" 2>/dev/null; then
        echo "  ✓ Frontend stopped (found by process name)"
        stopped=$((stopped + 1))
    else
        echo "  Frontend not running"
    fi
fi

echo ""
if [ $stopped -gt 0 ]; then
    echo "  Stopped $stopped service(s)."
else
    echo "  No services were running."
fi
echo "========================================="
