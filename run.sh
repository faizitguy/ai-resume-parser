#!/usr/bin/env bash
# Start the Resume Parser API, then print the command to launch the UI.
# Usage:  ./run.sh            (uses PORT 8010)
#         PORT=8020 ./run.sh  (override)
set -euo pipefail

PORT="${PORT:-8010}"

if [ ! -d ".venv" ]; then
  echo "No .venv found. Create it first:"
  echo "  python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt"
  exit 1
fi

# shellcheck disable=SC1091
source .venv/bin/activate

echo "Starting API on http://localhost:${PORT}  (docs at /docs)"
echo "In a second terminal, run the UI with:"
echo "  source .venv/bin/activate && API_BASE_URL=http://localhost:${PORT} streamlit run ui/streamlit_app.py"
echo

exec uvicorn app.main:app --reload --port "${PORT}"
