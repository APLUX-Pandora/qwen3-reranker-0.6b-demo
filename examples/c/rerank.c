/* Score three documents for one query with the C ABI and print them best first.
 * Usage: examples/c/rerank [model-file]
 *        (default: models/targets/pnpu/Qwen3-Reranker-0.6B-Q8_0.pnpu) */
#include <stdio.h>
#include <stdlib.h>

#include "pandora_reranker.h"

#define COUNT 3

int main(int argc, char** argv) {
  const char* model_file = argc > 1 ? argv[1] : "models/targets/pnpu/Qwen3-Reranker-0.6B-Q8_0.pnpu";
  const char* query = "What causes the seasons on Earth?";
  const char* documents[COUNT] = {
      "A marathon is 42.195 kilometres long.",
      "Seasons happen because Earth's axis is tilted, so each hemisphere receives more direct sunlight for part of "
      "the year.",
      "Ocean tides are caused mainly by the Moon's gravity pulling on the water.",
  };
  const char* queries[COUNT] = {query, query, query};

  pandora_reranker_t* model = NULL;
  if (pandora_reranker_create(model_file, NULL, &model) != PANDORA_RERANKER_OK) {
    fprintf(stderr, "load failed: %s\n", pandora_reranker_last_error());
    return 1;
  }
  float scores[COUNT];
  pandora_reranker_statistics_t stats = {.struct_size = sizeof(stats)};
  int rc = pandora_reranker_score(model, NULL, COUNT, queries, documents, scores, &stats);
  if (rc != PANDORA_RERANKER_OK) {
    fprintf(stderr, "score failed (%d): %s\n", rc, pandora_reranker_last_error());
    pandora_reranker_destroy(&model);
    return 1;
  }
  int order[COUNT] = {0, 1, 2};
  for (int i = 0; i < COUNT; ++i)
    for (int j = i + 1; j < COUNT; ++j)
      if (scores[order[j]] > scores[order[i]]) {
        int t = order[i];
        order[i] = order[j];
        order[j] = t;
      }
  printf("Query: %s\n", query);
  for (int i = 0; i < COUNT; ++i) printf("%d. %.4f  %s\n", i + 1, scores[order[i]], documents[order[i]]);
  printf("Tokens: %llu\n", (unsigned long long)stats.prompt_tokens);
  pandora_reranker_destroy(&model);
  return 0;
}
