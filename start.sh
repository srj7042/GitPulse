#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Ensure .env files exist
[ -f "$ROOT_DIR/backend/.env" ] || cp "$ROOT_DIR/backend/.env.example" "$ROOT_DIR/backend/.env"
[ -f "$ROOT_DIR/frontend/.env" ] || cp "$ROOT_DIR/frontend/.env.example" "$ROOT_DIR/frontend/.env"

# Setup backend venv if missing
if [ ! -d "$ROOT_DIR/backend/.venv" ]; then
  echo "Creating Python virtual environment..."
  python3 -m venv "$ROOT_DIR/backend/.venv"
  "$ROOT_DIR/backend/.venv/bin/pip" install -r "$ROOT_DIR/backend/requirements.txt"
fi

# Install frontend dependencies if missing
if [ ! -d "$ROOT_DIR/frontend/node_modules" ]; then
  echo "Installing frontend dependencies..."
  (cd "$ROOT_DIR/frontend" && npm install)
fi

if lsof -iTCP:8000 -sTCP:LISTEN -t >/dev/null 2>&1; then
  BLOCKING_PID=$(lsof -iTCP:8000 -sTCP:LISTEN -t | head -n 1)
  echo "ERROR: Port 8000 is already in use by PID $BLOCKING_PID:"
  ps -p "$BLOCKING_PID" -o pid,command=
  echo "Stop it first (e.g. kill -9 $BLOCKING_PID) and re-run ./start.sh"
  exit 1
fi

cleanup() {
  echo ""
  echo "Stopping GitPulse..."
  kill "${BACKEND_PID:-}" "${FRONTEND_PID:-}" 2>/dev/null || true
}
trap cleanup INT TERM EXIT

echo "Starting GitPulse Backend (http://127.0.0.1:8000)..."
(cd "$ROOT_DIR/backend" && .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload) &
BACKEND_PID=$!

echo "Starting GitPulse Frontend (http://127.0.0.1:5173)..."
(cd "$ROOT_DIR/frontend" && npm run dev) &
FRONTEND_PID=$!

echo "GitPulse is running! Open http://127.0.0.1:5173 (Ctrl+C to stop)"
wait
