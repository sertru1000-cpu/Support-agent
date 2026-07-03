#!/usr/bin/env bash
# Launches the Support Companion web chat (webapp/server.py) at
# http://127.0.0.1:8080. Run from anywhere: ./run.sh
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"

if [ ! -d venv ]; then
  echo "No venv found — creating one and installing requirements..."
  python3 -m venv venv
  source venv/bin/activate
  pip install -r requirements.txt
else
  source venv/bin/activate
fi

if [ ! -f .env ]; then
  echo "No .env found — copying .env.example. Edit it and set GOOGLE_API_KEY before running again." >&2
  cp .env.example .env
  exit 1
fi

python3 webapp/server.py
