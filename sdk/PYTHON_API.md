# Python API

`pandora_qwen3_reranker_0_6b` · Loads Qwen3-Reranker-0.6B on the Qualcomm NPU and scores how well each document answers a query.

## Quick start

```python
from pandora_qwen3_reranker_0_6b import RerankerModel

with RerankerModel.from_pretrained("models") as model:
    ranked = model.rerank("What causes the seasons on Earth?",
                          ["Earth's tilted axis changes how directly sunlight reaches each hemisphere.",
                           "A marathon is 42.195 kilometres long."], top_n=1)
    for item in ranked:
        print(item.index, item.relevance_score)
```

Each query and document pair is filled into the model's template with the instruction and scored on its own: the score is `sigmoid(logit("yes") - logit("no"))` of the answer token, the probability that the document meets the query, as in the [original model](https://huggingface.co/Qwen/Qwen3-Reranker-0.6B).

## API overview

| Name | Signature | Returns | Purpose |
| --- | --- | --- | --- |
| `RerankerModel.from_pretrained` | `(model_dir, *, runtime=None)` | `RerankerModel` | Load a model folder |
| `rerank` | `(query, documents, *, instruction=None, top_n=None)` | `tuple[RerankResult, ...]` | Rank documents for a query, best first |
| `rerank_with_metadata` | `(query, documents, *, instruction=None, top_n=None)` | `RerankOutput` | `rerank` plus token count and native timings |
| `score` | `(pairs, *, instruction=None)` | `numpy.ndarray` | Scores of `(query, document)` pairs in input order |
| `capabilities` | property | read-only mapping | What the loaded model supports (below) |
| `close` | `()` | `None` | Release the model; safe to call twice |

`RerankerModel` is also a context manager: `with` closes it.

`capabilities`:

| Key | Value |
| --- | --- |
| `model_id` | `"qwen3-reranker-0.6b"` |
| `inputs` | `("text",)` |
| `max_input_tokens` | Tokens of one templated pair, special tokens included: `8192` |
| `default_instruction` | `"Given a web search query, retrieve relevant passages that answer the query"` (the original model's default) |
| `score_range` | `(0.0, 1.0)` |
| `encoding_statistics` | `True`: `rerank_with_metadata` returns native timings |
| `max_concurrency` | `1`: calls on one model run one at a time |

## Parameters

### `from_pretrained`

| Parameter | Type | Default | Range / unit | Meaning |
| --- | --- | --- | --- | --- |
| `model_dir` | `str` or path | required | folder | The folder from [Get the model](../README.md#2-get-the-model): `models.json`, the shared files and the target for this device's SoC |
| `runtime` | `Runtime` or `None` | `None` | | Hardware settings; `None` applies the defaults. See [Runtime](RUNTIME_API.md) |

### `rerank` and `rerank_with_metadata`

| Parameter | Type | Default | Range / unit | Meaning |
| --- | --- | --- | --- | --- |
| `query` | `str` | required | non-blank | The query |
| `documents` | `list[str]` | required | at least one | Documents to rank; an empty string is allowed |
| `instruction` | `str` or `None` | `None` | non-blank | Replaces the whole default instruction; `None` uses `capabilities["default_instruction"]` |
| `top_n` | `int` or `None` | `None` | ≥ 1 | Return only the best N; `None` returns every document. A value above the number of documents returns all of them |

Each query and document pair, with the template, instruction and special tokens, must fit in `max_input_tokens`. If any pair is longer, the whole call raises `InputError` with `code == "context_length_exceeded"` and names the document; nothing is truncated.

### `score`

| Parameter | Type | Default | Range / unit | Meaning |
| --- | --- | --- | --- | --- |
| `pairs` | `list[tuple[str, str]]` | required | at least one | `(query, document)` pairs; queries non-blank |
| `instruction` | `str` or `None` | `None` | non-blank | As for `rerank` |

`rerank` and `score` give the same score for the same pair and instruction.

## Results and cleanup

### `RerankResult`

| Field | Type | Meaning |
| --- | --- | --- |
| `index` | `int` | Position of the document in the `documents` list |
| `relevance_score` | `float` | Relevance in the open interval (0, 1); higher is more relevant |

`rerank` returns a tuple of `RerankResult` sorted by `relevance_score`, highest first; equal scores keep the lower `index` first.

### `RerankOutput`

| Field | Type | Meaning |
| --- | --- | --- |
| `results` | `tuple[RerankResult, ...]` | Same as `rerank` |
| `prompt_tokens` | `int` | Tokens of all scored pairs, template and special tokens included |
| `statistics` | read-only mapping | `pairs`, `prompt_tokens`, `tokenize_ms`, `prefill_ms` (NPU prefill), `score_ms` (native encoding of all pairs), `total_native_request_ms` (the whole call in the native library) |

`score` returns a new `numpy.float32` array of shape `(N,)`.

### Errors

Every SDK error has a read-only `category`; `InputError` also has `code`.

| Exception | Category | When |
| --- | --- | --- |
| `InputError` (`ValueError`) | `input` | Wrong type, blank query or instruction (empty or only ASCII spaces, tabs and line breaks), empty list, invalid `top_n`, NUL characters; a pair over `max_input_tokens` (`code == "context_length_exceeded"`) |
| `ResourceError` (`OSError`) | `resource` | Model folder, file or this device's target missing or unreadable |
| `AuthorizationError` (`PermissionError`) | `authorization` | Aidlux LMS authorization failed |
| `BackendError` (`RuntimeError`) | `backend` | QNN, Genie or Runtime failure |
| `ClosedError` (`RuntimeError`) | `closed` | Call after `close()` |
| `BusyError` (`RuntimeError`) | `busy` | Not raised by the Python API, which runs calls one at a time; the C ABI reports concurrent calls |
| `InternalError` (`RuntimeError`) | `internal` | Unexpected SDK error |

All derive from `RerankerError`. After an input error the model stays usable.

### Lifecycle

`from_pretrained` loads synchronously. Calls from several threads run one at a time. `close()` waits for a running call, then releases the model; it is safe to call twice, and later calls raise `ClosedError`. Results and score arrays belong to the caller and stay valid after `close()`. Without a `with` block, call `close()` when done.

```python
model = RerankerModel.from_pretrained("models")
try:
    scores = model.score([("What causes the seasons on Earth?", "Earth's axis is tilted.")])
finally:
    model.close()
```

## Advanced

A custom instruction describes the task in your own words, for example `instruction="Given a programming question, retrieve code snippets that answer it"`. To change CPU affinity, performance mode or NPU device, see [Runtime](RUNTIME_API.md). See the [examples](../examples/README.md).
