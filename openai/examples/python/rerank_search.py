"""The SDK example over HTTP: rerank the same twelve documents with POST /v1/rerank and print the best five.

Uses only the Python standard library. Set OPENAI_BASE_URL (default http://localhost:7862/v1) and, for another
machine, OPENAI_API_KEY and SSL_CERT_FILE (see openai/README.md).
"""
import json
import os
import ssl
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "examples" / "data" / "search.json"
BASE_URL = os.environ.get("OPENAI_BASE_URL", "http://localhost:7862/v1").rstrip("/")
API_KEY = os.environ.get("OPENAI_API_KEY")
# The device's self-signed certificate for HTTPS from another machine.
CERT_FILE = os.environ.get("SSL_CERT_FILE")
MODEL = "qwen3-reranker-0.6b"
TOP_N = 5


def rerank(query, documents, top_n):
    body = json.dumps({"model": MODEL, "query": query, "documents": documents, "top_n": top_n}).encode()
    headers = {"Content-Type": "application/json"}
    if API_KEY:
        headers["Authorization"] = "Bearer " + API_KEY
    request = urllib.request.Request(BASE_URL + "/rerank", data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=300, context=ssl.create_default_context(cafile=CERT_FILE)) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        raise SystemExit("HTTP %d: %s" % (error.code, error.read().decode("utf-8", "replace"))) from None


def main():
    data = json.loads(DATA.read_text(encoding="utf-8"))
    documents = data["documents"]
    reply = rerank(data["query"], [d["text"] for d in documents], TOP_N)
    print("Query:", data["query"])
    for rank, item in enumerate(reply["results"], 1):
        doc = documents[item["index"]]
        print(f"{rank}. {doc['id']:<11} {item['relevance_score']:.4f}  {doc['text'][:60]}")
    print("Tokens:", reply["usage"]["total_tokens"])


if __name__ == "__main__":
    main()
