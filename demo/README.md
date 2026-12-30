# Web Demo

Complete [Install](../README.md#1-install) and [Get the model](../README.md#2-get-the-model). From the Demo root in the activated environment, run:

```bash
bash demo/run.sh --model-file models/targets/pnpu/Qwen3-Reranker-0.6B-Q8_0.pnpu --port 7863
```

Open `http://127.0.0.1:7863/` once the console reports that the Demo is listening. The status bar shows the device chip and model readiness.

- **Rerank documents** scores each selected document against one query and lists them from most to least relevant. Each result shows its rank, title, an excerpt, and a relevance score from 0 to 1. Select an example to fill the query and choose its documents, then select **Rerank**. Try **Chinese query, English documents** and **Paraphrased query** to rank the same English document first with two different Chinese questions, and **Relevant and irrelevant mixed** to see unrelated documents fall to the bottom. Set **Top N** to show only the best matches. **Advanced** holds the instruction that tells the model what counts as relevant; leave it empty to use the default shown there.
- **Document library** starts with a bilingual sample library. Expand a title to read the full text, and use the checkboxes to choose which documents are ranked. Paste one document or upload one UTF-8 `.txt` file (up to 128 KiB), then select **Add document**. The library holds up to 200 documents. Additions are shared by visitors to this instance and reset when the server restarts. The query and each document together must fit the model's 8,192-token limit; the page names any document that does not.

The performance panel shows model load and the first rerank separately. Rerank times are the model's on-device scoring of every selected query-document pair, added together, and exclude tokenization, request queueing, network, and browser rendering. The average divides that time by the number of documents scored. Input tokens count every query-document pair, including the instruction and the prompt template. Model load time shows **API already running** when the Demo reuses an API server that was started earlier.

The Web Demo calls the local rerank API (`http://127.0.0.1:7862/v1` by default) instead of importing the model SDK directly. If the API server is already running (for example via `sh openai/start.sh --model-file ...`), `demo/run.sh` reuses it and leaves it running; otherwise it starts a local API server automatically and stops it on `Ctrl+C`, on errors, and when the Demo is terminated.

Use `--api-base` to connect to an existing rerank API server, or `--model-file` to select the `.pnpu` model file when auto-starting. To connect from another machine on a trusted network, add `--host 0.0.0.0` and open the device's address on the selected port. This Demo has no sign-in. The Web Demo and the examples share the NPU: stop the Web Demo before running the examples. Stop it with `Ctrl+C`.
