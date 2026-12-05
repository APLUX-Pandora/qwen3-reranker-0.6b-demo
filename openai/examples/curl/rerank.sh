#!/bin/sh
# POST /v1/rerank with curl: three documents, the best two with their text.
# Set OPENAI_BASE_URL (default http://localhost:7862/v1) and, for another machine, OPENAI_API_KEY.
set -eu
BASE_URL="${OPENAI_BASE_URL:-http://localhost:7862/v1}"
set -- -H "Content-Type: application/json"
if [ -n "${OPENAI_API_KEY:-}" ]; then
  set -- "$@" -H "Authorization: Bearer $OPENAI_API_KEY"
fi
curl -sS "$BASE_URL/rerank" "$@" -d '{
  "model": "qwen3-reranker-0.6b",
  "query": "What causes the seasons on Earth?",
  "documents": [
    "A marathon is 42.195 kilometres long.",
    "Seasons happen because Earth'"'"'s axis is tilted about 23.5 degrees, so each hemisphere receives more direct sunlight for part of the year.",
    "Ocean tides are caused mainly by the Moon'"'"'s gravity pulling on the water."
  ],
  "top_n": 2,
  "return_documents": true
}'
echo
