#!/usr/bin/env bash
# One-command local setup for the Salesforce AI Assistant.
# Installs backend + frontend deps, copies .env files, ingests sample docs.
# Requires GROQ_API_KEY (free, get it at https://console.groq.com).

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

bold() { printf "\033[1m%s\033[0m\n" "$*"; }
info() { printf "\033[34m▶\033[0m %s\n" "$*"; }
ok()   { printf "\033[32m✓\033[0m %s\n" "$*"; }
warn() { printf "\033[33m!\033[0m %s\n" "$*"; }

bold "Salesforce AI Assistant — local setup"
echo

info "Checking prerequisites…"
command -v python3 >/dev/null || { echo "✗ python3 not found"; exit 1; }
command -v node    >/dev/null || { echo "✗ node not found";    exit 1; }
command -v npm     >/dev/null || { echo "✗ npm not found";     exit 1; }
ok "python3, node, npm present"
echo

bold "Backend"
cd "$ROOT/backend"

if [ ! -d ".venv" ]; then
  info "Creating Python venv (.venv)…"
  python3 -m venv .venv
fi
# shellcheck disable=SC1091
source .venv/bin/activate

info "Installing Python dependencies (this downloads the embedding model on first run)…"
pip install --upgrade pip >/dev/null
pip install -r requirements.txt
ok "backend deps installed"

if [ ! -f ".env" ]; then
  cp .env.example .env
  warn "Wrote backend/.env from .env.example — edit it and set GROQ_API_KEY"
  warn "Get a free key at https://console.groq.com (no credit card required)"
fi
echo

# Ingest sample docs
if grep -q "^GROQ_API_KEY=gsk_" .env 2>/dev/null && ! grep -q "your_groq_api_key_here" .env; then
  bold "Ingesting sample documentation"
  cd "$ROOT"
  python scripts/ingest_docs.py --dir backend/data/sample_docs || warn "ingestion failed"
  echo
else
  warn "Skipping ingestion — set GROQ_API_KEY in backend/.env first, then run:"
  warn "    python scripts/ingest_docs.py --dir backend/data/sample_docs"
  echo
fi

bold "Frontend"
cd "$ROOT/frontend"
info "Installing npm dependencies…"
npm install
ok "frontend deps installed"

if [ ! -f ".env" ]; then
  cp .env.example .env
  ok "wrote frontend/.env from .env.example"
fi
echo

bold "All set! 🎉"
cat <<EOM

Next steps:

  1) Set GROQ_API_KEY in backend/.env (free at https://console.groq.com)

  2) Ingest the sample docs (only needed once after setting the key):
       python scripts/ingest_docs.py --dir backend/data/sample_docs

  3) Start the backend:
       cd backend && source .venv/bin/activate && uvicorn app.main:app --reload

  4) Start the frontend (separate terminal):
       cd frontend && npm run dev

  Then open http://localhost:5173

  To deploy for FREE, see DEPLOYMENT.md.

EOM
