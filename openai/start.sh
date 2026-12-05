#!/bin/sh
# Start the rerank API server from the Demo root (default port 7862). Options: python openai/serve.py --help
set -eu
cd "$(dirname "$0")/.."
exec python openai/serve.py "$@"
