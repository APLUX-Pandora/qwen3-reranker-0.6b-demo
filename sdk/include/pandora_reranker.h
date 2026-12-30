/* Qwen3-Reranker-0.6B on the Qualcomm NPU (PNPU): C ABI.
 *
 * pandora_reranker_create / pandora_reranker_create_ex -> pandora_reranker_score ... -> pandora_reranker_destroy
 *
 * Every pair is one input built from the model's template (instruction, query, document) and is scored
 * independently: score = sigmoid(logit("yes") - logit("no")) of the last token, in the open interval (0, 1).
 */
#ifndef PANDORA_RERANKER_H
#define PANDORA_RERANKER_H

#include <stddef.h>
#include <stdint.h>

#include "pandora_runtime.h"

#ifdef __cplusplus
extern "C" {
#endif

#define PANDORA_RERANKER_VERSION "2.0.0"

#if defined(__GNUC__)
#define PANDORA_RERANKER_API __attribute__((visibility("default")))
#else
#define PANDORA_RERANKER_API
#endif

typedef struct pandora_reranker pandora_reranker_t;

enum {
  PANDORA_RERANKER_OK = 0,
  PANDORA_RERANKER_ERROR_INPUT = 1,          /* invalid argument, text or unsupported package format */
  PANDORA_RERANKER_ERROR_CONTEXT_LENGTH = 2, /* a pair exceeds max_input_tokens; see statistics.failed_index */
  PANDORA_RERANKER_ERROR_RESOURCE = 3,       /* model file missing or unreadable */
  PANDORA_RERANKER_ERROR_AUTHORIZATION = 4,  /* LMS authorization failed */
  PANDORA_RERANKER_ERROR_BACKEND = 5,        /* PNPU or Runtime failure */
  PANDORA_RERANKER_ERROR_BUSY = 6,           /* another call is running on this model */
  PANDORA_RERANKER_ERROR_CLOSED = 7,         /* null or destroyed model */
  PANDORA_RERANKER_ERROR_INTERNAL = 8,       /* unexpected SDK error */
  PANDORA_RERANKER_ERROR_UNSUPPORTED = 9     /* unsupported option, performance_mode or NPU device_id */
};

typedef struct {
  uint32_t struct_size;            /* set by the caller: sizeof(pandora_reranker_info_t) */
  uint32_t max_input_tokens;       /* tokens of one templated pair, special tokens included */
  uint32_t max_concurrency;        /* 1: one call at a time */
  const char* model_id;            /* owned by the model, valid until destroy */
  const char* default_instruction; /* owned by the model, valid until destroy */
} pandora_reranker_info_t;

typedef struct {
  uint32_t struct_size;           /* set by the caller: sizeof(pandora_reranker_statistics_t) */
  uint32_t pairs;                 /* pairs scored */
  uint64_t prompt_tokens;         /* tokens of all templated pairs, special tokens included */
  int64_t failed_index;           /* first pair that failed validation, or -1 */
  uint32_t failed_tokens;         /* tokens of that pair when it exceeded the limit, else 0 */
  double tokenize_ms;             /* template and tokenization */
  double prefill_ms;              /* NPU prefill of all pairs */
  double score_ms;                /* per-pair native scoring, from reset to logits, summed */
  double total_native_request_ms; /* the whole call inside the library */
} pandora_reranker_statistics_t;

/* "2.0.0"; static storage. */
PANDORA_RERANKER_API const char* pandora_reranker_version(void);

/* Message of the last failed call on this thread; never NULL, valid until the next call on this thread. */
PANDORA_RERANKER_API const char* pandora_reranker_last_error(void);

/* Loads an encrypted .pnpu model file with default PNPU options (async_init=true, load_threads=3).
 * runtime: NULL for the default Runtime owned by the model, or a borrowed handle; the model keeps its own
 * reference, so the handle may be destroyed afterwards. On failure *out is NULL. */
PANDORA_RERANKER_API int pandora_reranker_create(const char* model_file, const pandora_runtime_t* runtime,
                                                 pandora_reranker_t** out);

/* Loads an encrypted .pnpu model file with optional JSON options:
 *   options_json={"model_file":"...pnpu","async_init":true,"load_threads":3}
 * model_file may be passed via the first argument or inside options_json. On failure *out is NULL. */
PANDORA_RERANKER_API int pandora_reranker_create_ex(const char* model_file, const pandora_runtime_t* runtime,
                                                    const char* options_json, pandora_reranker_t** out);

/* Fills *info (struct_size first). */
PANDORA_RERANKER_API int pandora_reranker_get_info(const pandora_reranker_t* model, pandora_reranker_info_t* info);

/* Query model metadata and capabilities as a JSON string. Free *out_json with pandora_reranker_free_string(). */
PANDORA_RERANKER_API int pandora_reranker_query_json(const pandora_reranker_t* model, char** out_json);

/* Free a string returned by pandora_reranker_query_json(). NULL is a no-op. */
PANDORA_RERANKER_API void pandora_reranker_free_string(char* str);

/* Scores count >= 1 pairs. queries[i], documents[i]: UTF-8; queries non-blank. instruction: NULL for the
 * default instruction, else a non-blank UTF-8 string. Blank: empty or only ASCII spaces, tabs and line breaks.
 * scores: caller-owned array of count floats.
 * All pairs are templated and checked before any runs; on error no score is valid.
 * stats may be NULL. Inputs are borrowed for the duration of the call. */
PANDORA_RERANKER_API int pandora_reranker_score(pandora_reranker_t* model, const char* instruction, size_t count,
                                                const char* const* queries, const char* const* documents,
                                                float* scores, pandora_reranker_statistics_t* stats);

/* Releases the model and sets *model to NULL. Safe on NULL and on an already destroyed handle. Must not
 * run concurrently with pandora_reranker_score on the same model. */
PANDORA_RERANKER_API int pandora_reranker_destroy(pandora_reranker_t** model);

#ifdef __cplusplus
}
#endif
#endif
