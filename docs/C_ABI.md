# C ABI

`sdk/include/pandora_reranker.h` · `sdk/lib/libpandora_reranker.so` · Loads Qwen3-Reranker-0.6B on the Qualcomm NPU with PNPU and scores how well each document answers a query.

## Build and link

From the Demo root, compile against the shipped header and library; the library bundles its PNPU runtime and Hexagon HTP DSP skels under `sdk/lib/pnpu/`:

```bash
runtime_dir=$(python -c "import pathlib,pandora_runtime; print(pathlib.Path(pandora_runtime.__file__).parent)")
cc -std=c99 -I sdk/include your_app.c -L sdk/lib -L"$runtime_dir" -Wl,--no-as-needed -l:libpandora_runtime.so.5 -Wl,--as-needed -Wl,-rpath,"$runtime_dir" -lpandora_reranker -Wl,-rpath,'$ORIGIN/sdk/lib' -o your_app
```

The Runtime library comes from its wheel: first install it in the same environment as in the [SDK installation](../sdk/README.md#install). A deployment without Python must put `libpandora_runtime.so.5` where the system loader finds it.

`sdk/lib/libpandora_reranker.so` statically merges the PNPU host engine into a single library and locates the 5-architecture Hexagon HTP DSP skels in the sibling `sdk/lib/pnpu/` directory automatically at runtime.

## Lifecycle

```text
pandora_reranker_create / pandora_reranker_create_ex → pandora_reranker_get_info / pandora_reranker_query_json → pandora_reranker_score … → pandora_reranker_destroy
```

`create` loads an encrypted `.pnpu` model file with default PNPU options (`async_init=true`, `load_threads=3`); `create_ex` accepts optional `options_json` (`model_file`, `async_init`, `load_threads`). On failure the output handle is NULL and nothing needs cleaning up, so the call can be repeated after fixing the cause. A failed `score` leaves the model usable. `destroy` is the last call on a handle.

## Functions

| Function | Purpose | Returns |
| --- | --- | --- |
| `pandora_reranker_version()` | Library version, `"2.0.0"` | static string |
| `pandora_reranker_last_error()` | Message of the last failed call on this thread | string, valid until the next call on the thread |
| `pandora_reranker_create(model_file, runtime, &model)` | Load an encrypted `.pnpu` model file. `runtime`: NULL for the default settings, or a `pandora_runtime_t*` (the model takes its own reference) | error code |
| `pandora_reranker_create_ex(model_file, runtime, options_json, &model)` | Load an encrypted `.pnpu` model file with JSON options, e.g. `{"model_file":"models/targets/pnpu/Qwen3-Reranker-0.6B-Q8_0.pnpu","async_init":true,"load_threads":3}` | error code |
| `pandora_reranker_get_info(model, &info)` | `max_input_tokens`, `max_concurrency`, `model_id`, `default_instruction` (strings owned by the model) | error code |
| `pandora_reranker_query_json(model, &out_json)` | Query model format, authorization and runtime metadata as a JSON string; free with `pandora_reranker_free_string` | error code |
| `pandora_reranker_free_string(str)` | Free a string returned by `pandora_reranker_query_json`; NULL is a no-op | void |
| `pandora_reranker_score(model, instruction, count, queries, documents, scores, &stats)` | Score `count` pairs. `instruction`: NULL for the default. `scores`: caller array of `count` floats in (0, 1). `stats` may be NULL | error code |
| `pandora_reranker_destroy(&model)` | Release the model and set the handle to NULL; safe on NULL | error code |

Set `struct_size` of `pandora_reranker_info_t` and `pandora_reranker_statistics_t` before the call. Because this is a pure text-reranking model without autoregressive sampling or `request_json` generation parameters, the generative PNPU option `prefill_error_threshold` (`0..99`, default `0`) is not exposed on `score` calls (effective value is fixed at `0`). The statistics carry `pairs`, `prompt_tokens`, `failed_index`, `failed_tokens`, `tokenize_ms`, `prefill_ms`, `score_ms` and `total_native_request_ms`.

## Error codes

| Code | Meaning | What the caller should do |
| --- | --- | --- |
| `PANDORA_RERANKER_OK` (0) | Success | |
| `PANDORA_RERANKER_ERROR_INPUT` (1) | Invalid argument, text, `options_json`, unencrypted weight files or tampered `.pnpu`; `stats.failed_index` names the pair when one is at fault | Fix the input |
| `PANDORA_RERANKER_ERROR_CONTEXT_LENGTH` (2) | A pair exceeds `max_input_tokens`; `stats.failed_index` and `stats.failed_tokens` say which and how long | Shorten or split that document |
| `PANDORA_RERANKER_ERROR_RESOURCE` (3) | Model file missing or unreadable | Download the model as in [Model setup](MODEL_SETUP.md) |
| `PANDORA_RERANKER_ERROR_AUTHORIZATION` (4) | Aidlux LMS authorization failed | Check `sudo lms check` |
| `PANDORA_RERANKER_ERROR_BACKEND` (5) | PNPU or Runtime failure | Report the message; reload the model |
| `PANDORA_RERANKER_ERROR_BUSY` (6) | Another call or PNPU model instance is active | Serialize calls on one model |
| `PANDORA_RERANKER_ERROR_CLOSED` (7) | NULL or destroyed model | Create the model again |
| `PANDORA_RERANKER_ERROR_INTERNAL` (8) | Unexpected error | Report the message |
| `PANDORA_RERANKER_ERROR_UNSUPPORTED` (9) | Unsupported option, `performance_mode`, or NPU `device_id` | Check supported options in [Runtime](../sdk/RUNTIME_API.md) |

## Threads and ownership

One model runs one `score` call at a time; a concurrent call on the same model returns `PANDORA_RERANKER_ERROR_BUSY`. `destroy` must not run while `score` runs on the same model. Input strings are borrowed for the duration of the call; the caller owns the `scores` array. Strings from `get_info` stay valid until `destroy`. No C++ exception crosses the C boundary.

## Example

A complete program is in [examples/c/rerank.c](../examples/c/rerank.c).
