#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

if ! command -v python3 >/dev/null 2>&1; then
  echo "Python 3 is required. Install Python 3.10+ and its venv package first."
  exit 1
fi

python3 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e .

echo
echo "Setup complete."
echo "Next:"
echo "  source .venv/bin/activate"
echo "  python scripts/hardware_report.py"
echo "  uvicorn app.main:app --host 127.0.0.1 --port 8765"
