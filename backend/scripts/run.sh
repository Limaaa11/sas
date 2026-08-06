#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

if [ -f venv/bin/activate ]; then
    # shellcheck disable=SC1091
    source venv/bin/activate
fi

export $(grep -v '^#' .env 2>/dev/null | xargs) 2>/dev/null || true

echo "==> Starting FastAPI (reload enabled)"
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
