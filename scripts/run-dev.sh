#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT/backend"
uv sync
uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8000 &
PID1=$!
cd "$ROOT/frontend"
pnpm dev --host 127.0.0.1 --port 3000 &
PID2=$!
trap 'kill $PID1 $PID2 2>/dev/null' EXIT
wait
