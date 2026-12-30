# OpenAI-compatible API

Rerank documents for a query with Qwen3-Reranker-0.6B over HTTP, in the request format used by Cohere, Jina, vLLM and Dify.
This server exposes the rerank API only (`POST /v1/rerank`). OpenAI has no rerank endpoint; this follows the Cohere / Jina format that RAG frameworks already speak.

## Quick start

On the device, from the Demo root, after [Install](../README.md#1-install) and [Get the model](../README.md#2-get-the-model):

```bash
sh openai/start.sh --model-file models/targets/pnpu/Qwen3-Reranker-0.6B-Q8_0.pnpu --port 7862
```

Startup options:

| Option | Default | Purpose |
| --- | --- | --- |
| `--model-file` | required | Explicit path to the encrypted `.pnpu` file |
| `--load-threads` | `3` | Parallel loading threads (`1..16`) |
| `--async-init` / `--no-async-init` | `--async-init` | Enable or disable parallel initialization |
| `--host`, `--port` | `0.0.0.0`, `7862` | Listen address and port |

Leave it running (default port `7862`, separate from LM demos on `7860` and embedding demos on `7861`). In a second terminal on the device, enter the Demo root, activate the environment and call it with curl:

```bash
cd qwen3-reranker-0.6b-demo
source .venv/bin/activate
sh openai/examples/curl/rerank.sh
```

```text
{"id":"rerank-24ff072e792029f1cf7a442e","model":"qwen3-reranker-0.6b","results":[{"index":1,"relevance_score":0.997873,"document":{"text":"Seasons happen because Earth's axis is tilted about 23.5 degrees, so each hemisphere receives more direct sunlight for part of the year."}},{"index":2,"relevance_score":0.002221,"document":{"text":"Ocean tides are caused mainly by the Moon's gravity pulling on the water."}}],"usage":{"prompt_tokens":292,"total_tokens":292}}
```

Or from Python:

```bash
python openai/examples/python/rerank_search.py
```

```text
Query: What causes the seasons on Earth?
1. astro-02    0.9983  地球自转轴倾斜约 23.5 度，南北半球在一年中轮流得到更直射的阳光，于是形成了四季。
2. astro-01    0.9979  Seasons happen because Earth's axis is tilted about 23.5 deg
3. astro-03    0.6448  Earth's distance from the Sun changes only slightly during i
4. astro-06    0.0146  The Moon goes through a full cycle of phases about every 29.
5. weather-05  0.0090  Monsoon seasons in South Asia follow a yearly reversal of th
Tokens: 1172
```

## Examples

Each Python example sends the same query and documents as the [SDK example](../examples/README.md) of the same name and prints the same order.

| Example | What it does |
| --- | --- |
| [python/rerank_search.py](examples/python/rerank_search.py) | Rerank twelve documents for one query and print the top five |
| [curl/rerank.sh](examples/curl/rerank.sh) | Rerank three documents with curl and return the best two with their text |

The C example has no HTTP counterpart: it shows the native C ABI, which the server itself uses through the SDK.

## Request

```json
{"model": "qwen3-reranker-0.6b", "query": "<query>", "documents": ["<doc 1>", "<doc 2>"], "top_n": 3, "return_documents": true}
```

`documents` may also be `{"text": "..."}` objects. Optional `instruction` replaces the default instruction ("Given a web search query, retrieve relevant passages that answer the query"). Results are sorted by `relevance_score` (0 to 1), highest first; `index` is the document's position in your list.

## Use it from RAG frameworks

- **Dify / RAGFlow**: add an OpenAI-API-compatible (or Jina / Cohere) rerank provider with model `qwen3-reranker-0.6b`. On another machine, start the server with an API key and use base URL `https://<device-ip>:7862/v1`, that key, and trust the device's certificate, as in [Call it from another machine](#call-it-from-another-machine); plain HTTP from another machine is refused. When Dify or RAGFlow runs on the device itself, use `http://localhost:7862/v1` without a key.
- **LangChain**: the Cohere and Jina rerankers in LangChain call their vendors' own URLs, so use a small document compressor that calls the device. It needs two packages in your environment:

```bash
pip install requests langchain-core
```

```python
import requests
from langchain_core.documents import BaseDocumentCompressor, Document


class DeviceReranker(BaseDocumentCompressor):
    base_url: str = "http://localhost:7862/v1"
    model: str = "qwen3-reranker-0.6b"
    top_n: int = 3

    def compress_documents(self, documents, query, callbacks=None):
        reply = requests.post(f"{self.base_url}/rerank", timeout=300, json={
            "model": self.model, "query": query, "top_n": self.top_n,
            "documents": [d.page_content for d in documents]})
        reply.raise_for_status()
        return [Document(page_content=documents[r["index"]].page_content,
                         metadata={**documents[r["index"]].metadata, "relevance_score": r["relevance_score"]})
                for r in reply.json()["results"]]
```

Use it as the `base_compressor` of a `ContextualCompressionRetriever`. From another machine, set `base_url` to the HTTPS address below and add the `Authorization: Bearer <your-key>` header.

- **Two-stage RAG (optional)**: recall top-K candidates from a local Embedding Demo server (started separately on port `7861`), then rerank them with this server on port `7862`:

```python
import json
import urllib.request

def post(url, payload):
    req = urllib.request.Request(url, json.dumps(payload).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as resp:
        return json.load(resp)

query, docs = "What causes the seasons on Earth?", ["...", "..."]
embs = [d["embedding"] for d in post("http://localhost:7861/v1/embeddings",
                                     {"model": "qwen3-embedding-0.6b", "input": [query, *docs]})["data"]]
q_vec, doc_vecs = embs[0], embs[1:]
top_k = sorted(range(len(docs)), key=lambda i: sum(a * b for a, b in zip(q_vec, doc_vecs[i])), reverse=True)[:5]
candidates = [docs[i] for i in top_k]
ranked = post("http://localhost:7862/v1/rerank",
              {"model": "qwen3-reranker-0.6b", "query": query, "documents": candidates, "top_n": 3})["results"]
for r in ranked:
    print(r["relevance_score"], candidates[r["index"]])
```

## Call it from another machine

Start the server with an API key of your choice in a file:

```bash
sh openai/start.sh --model-file models/targets/pnpu/Qwen3-Reranker-0.6B-Q8_0.pnpu --api-key-file <key-file>
```

Copy `run/tls/cert.pem` from the device to the other machine, then:

```bash
export SSL_CERT_FILE=<path-to>/cert.pem
export OPENAI_BASE_URL=https://<device-ip>:7862/v1
export OPENAI_API_KEY=<your-key>
python openai/examples/python/rerank_search.py
```

## Limits

- Each query + document pair, with the instruction, template and special tokens, may have up to 8192 tokens. A longer pair is rejected with `context_length_exceeded`; nothing is truncated.
- Stateless: requests are not saved to disk. LM and embedding endpoints return 404.
- One request at a time; up to 16 wait in order for 300 s.

See [HTTP_API.md](HTTP_API.md) for every endpoint, field and error.
