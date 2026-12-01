#!/usr/bin/env bash
# CRED LEARN AI Backend Starter Script

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR"

echo "=============================================="
echo "🛡️  CRED LEARN AI – Backend Service"
echo "=============================================="

# Activate virtualenv
if [ -f "$DIR/venv/bin/activate" ]; then
    source "$DIR/venv/bin/activate"
else
    echo "Virtualenv not found. Please create one with python3 -m venv venv"
    exit 1
fi

echo "Starting FastAPI server on http://127.0.0.1:8000..."
cd "$DIR/backend"
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
