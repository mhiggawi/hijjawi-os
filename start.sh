#!/bin/bash
DIR="$(dirname "$(realpath "$0")")"
cd "$DIR"

# Kill any existing instance on port 8100
fuser -k 8100/tcp 2>/dev/null || true
sleep 1

"$DIR/venv/bin/uvicorn" main:app \
  --host 0.0.0.0 \
  --port 8100 \
  --workers 1 \
  --app-dir "$DIR"
