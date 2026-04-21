#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT/backend"
uv sync
cd "$ROOT/frontend"
pnpm install
pnpm build
echo "前端产物: $ROOT/frontend/.output/public"
echo "启动后端: cd $ROOT/backend && uv run uvicorn app.main:app --host 0.0.0.0 --port 8000"
