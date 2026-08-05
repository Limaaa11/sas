#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

echo "==> Creating virtualenv (venv)"
python3.11 -m venv venv

echo "==> Installing dependencies"
./venv/bin/pip install --upgrade pip
./venv/bin/pip install -r requirements.txt

if [ ! -f .env ]; then
    echo "==> Creating .env from .env.example"
    cp .env.example .env
    echo "    Edit backend/.env with your real Supabase/Redis/Resend credentials."
else
    echo "==> .env already exists, skipping"
fi

echo ""
echo "Setup complete. Next steps:"
echo "  1. Edit backend/.env"
echo "  2. source venv/bin/activate"
echo "  3. ./scripts/run.sh"
