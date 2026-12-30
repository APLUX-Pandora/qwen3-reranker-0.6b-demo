#!/bin/sh
# Start the rerank API server from the Demo root (default port 7862). Options: python openai/serve.py --help
set -eu
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$ROOT"
if [ -x "$ROOT/.venv/bin/python" ]; then
  PY="$ROOT/.venv/bin/python"
else
  PY=python3
fi
exec "$PY" "$ROOT/openai/serve.py" "$@"
