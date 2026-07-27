#!/usr/bin/env bash
# Start FastAPI (internal) + Next.js (public). Next proxies /api -> :8000.
set -e

uvicorn api.app:app --host 127.0.0.1 --port 8000 &
API_PID=$!

# If the API dies, take the container down too.
trap "kill $API_PID 2>/dev/null || true" EXIT

cd web
exec npm run start -- -p "${PORT:-7860}" -H 0.0.0.0
