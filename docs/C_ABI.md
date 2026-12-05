# C ABI

`sdk/include/pandora_reranker.h` · `sdk/lib/libpandora_reranker.so` · Loads Qwen3-Reranker-0.6B on the Qualcomm NPU and scores how well each document answers a query.

## Build and link

From the Demo root, compile against the shipped header and library; the library carries its QNN runtime:

```bash
runtime_dir=$(python -c "import pathlib,pandora_runtime; print(pathlib.Path(pandora_runtime.__file__).parent)")
cc -std=c99 -I sdk/include your_app.c -L sdk/lib -L"$runtime_dir" -Wl,--no-as-needed -l:libpandora_runtime.so.5 -Wl,--as-needed -Wl,-rpath,"$runtime_dir" -lpandora_reranker -Wl,-rpath,'$ORIGIN/sdk/lib' -o your_app
```

The Runtime library comes from its wheel: first install it in the same environment as in the [SDK installation](../sdk/README.md#install). A deployment without Python must put `libpandora_runtime.so.5` where the system loader finds it.

## Lifecycle

```text
pandora_reranker_create → pandora_reranker_get_info → pandora_reranker_score … → pandora_reranker_destroy
```

`create` loads the model folder (the same folder the Python SDK uses); on failure the output handle is NULL and nothing needs cleaning up, so the call can be repeated after fixing the cause. A failed `score` leaves the model usable. `destroy` is the last call on a handle.

## Functions

| Function | Purpose | Returns |
| --- | --- | --- |
| `pandora_reranker_version()` | Library version, `"1.0.0"` | static string |
| `pandora_reranker_last_error()` | Message of the last failed call on this thread | string, valid until the next call on the thread |
| `pandora_reranker_create(model_dir, runtime, &model)` | Load a model folder. `runtime`: NULL for the default settings, or a `pandora_runtime_t*` (the model takes its own reference) | error code |
| `pandora_reranker_get_info(model, &info)` | `max_input_tokens`, `max_concurrency`, `model_id`, `default_instruction` (strings owned by the model) | error code |
| `pandora_reranker_score(model, instruction, count, queries, documents, scores, &stats)` | Score `count` pairs. `instruction`: NULL for the default. `scores`: caller array of `count` floats in (0, 1). `stats` may be NULL | error code |
| `pandora_reranker_destroy(&model)` | Release the model and set the handle to NULL; safe on NULL | error code |

Set `struct_size` of `pandora_reranker_info_t` and `pandora_reranker_statistics_t` before the call. The statistics carry `pairs`, `prompt_tokens`, `failed_index`, `failed_tokens`, `tokenize_ms`, `prefill_ms`, `score_ms` and `total_native_request_ms`.

## Error codes

| Code | Meaning | What the caller should do |
| --- | --- | --- |
| `PANDORA_RERANKER_OK` (0) | Success | |
| `PANDORA_RERANKER_ERROR_INPUT` (1) | Invalid argument or text; `stats.failed_index` names the pair when one is at fault | Fix the input |
| `PANDORA_RERANKER_ERROR_CONTEXT_LENGTH` (2) | A pair exceeds `max_input_tokens`; `stats.failed_index` and `stats.failed_tokens` say which and how long | Shorten or split that document |
| `PANDORA_RERANKER_ERROR_RESOURCE` (3) | Model folder, file or this device's target missing or unreadable | Download the model as in [Model setup](MODEL_SETUP.md) |
| `PANDORA_RERANKER_ERROR_AUTHORIZATION` (4) | Aidlux LMS authorization failed | Check `sudo lms check` |
| `PANDORA_RERANKER_ERROR_BACKEND` (5) | QNN, Genie or Runtime failure | Report the message; reload the model |
| `PANDORA_RERANKER_ERROR_BUSY` (6) | Another call is running on this model | Serialize calls on one model |
| `PANDORA_RERANKER_ERROR_CLOSED` (7) | NULL or destroyed model | Create the model again |
| `PANDORA_RERANKER_ERROR_INTERNAL` (8) | Unexpected error | Report the message |

## Threads and ownership

One model runs one `score` call at a time; a concurrent call on the same model returns `PANDORA_RERANKER_ERROR_BUSY`. `destroy` must not run while `score` runs on the same model. Input strings are borrowed for the duration of the call; the caller owns the `scores` array. Strings from `get_info` stay valid until `destroy`. No C++ exception crosses the C boundary.

## Example

A complete program is in [examples/c/rerank.c](../examples/c/rerank.c).
