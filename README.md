# Qwen3-Reranker-0.6B

<p align="center">
  <a href="https://huggingface.co/APLUX-Pandora/Qwen3-Reranker-0.6B"><img src="https://img.shields.io/badge/Hugging%20Face-QWEN3--RERANKER--0.6B-E3B800?style=for-the-badge&amp;logo=huggingface&amp;logoColor=FFD21E&amp;labelColor=555555" alt="Hugging Face: Qwen3-Reranker-0.6B"></a>
  <a href="https://github.com/APLUX-Pandora/qwen3-reranker-0.6b-demo"><img src="https://img.shields.io/badge/GitHub-QWEN3--RERANKER--0.6B-000000?style=for-the-badge&amp;logo=github&amp;logoColor=white&amp;labelColor=555555" alt="GitHub: Qwen3-Reranker-0.6B"></a>
</p>

Score how well each document answers a query and rerank the documents on compatible Qualcomm NPUs with PNPU.

Based on [Qwen3-Reranker-0.6B](https://huggingface.co/Qwen/Qwen3-Reranker-0.6B).

**Demo recording:** reserved for a post-release recording.

## 1. Install

Clone the Demo and enter its root directory:

```bash
git clone https://github.com/APLUX-Pandora/qwen3-reranker-0.6b-demo.git
cd qwen3-reranker-0.6b-demo
```

### Prepare the device

Use a compatible Linux device with Aidlux LMS and the required drivers, DSP firmware and BSP/FastRPC support. The SDK includes its PNPU runtime libraries; no separate runtime installation or path configuration is required.

Check the activation:

```bash
sudo lms check
```

Continue only when it returns true.

Install the system packages the Demo needs:

```bash
sudo apt install python3-venv
```

### Install the Demo and SDK

Use Python 3.10–3.12. Create and activate the Demo environment, then install:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

This installs the SDK, the Web Demo and the Hugging Face CLI. To use only the SDK in your own application, see the [SDK installation](sdk/README.md#install).

## 2. Get the model

A single encrypted `.pnpu` model file works across all supported devices. For a private model, run `hf auth login` first.

| File | Quantization |
| --- | --- |
| `targets/pnpu/Qwen3-Reranker-0.6B-Q8_0.pnpu` | Q8_0 |

```bash
hf download APLUX-Pandora/Qwen3-Reranker-0.6B --local-dir models --include "targets/pnpu/Qwen3-Reranker-0.6B-Q8_0.pnpu"
```

See [Model setup](docs/MODEL_SETUP.md) for device requirements, target details and troubleshooting.

## 3. Run the Web Demo

```bash
bash demo/run.sh --model-file models/targets/pnpu/Qwen3-Reranker-0.6B-Q8_0.pnpu --port 7863
```

Open `http://127.0.0.1:7863/` once the console reports that the Demo is listening. Select an example to fill the query and choose documents, then select **Rerank**. To open the page from another machine on a trusted network, add `--host 0.0.0.0`. Stop it with `Ctrl+C`. See the [Web Demo guide](demo/README.md).

## 4. Python Usage

In the same environment, from the Demo root:

```python
from pandora_qwen3_reranker_0_6b import RerankerModel

with RerankerModel.from_pretrained("models/targets/pnpu/Qwen3-Reranker-0.6B-Q8_0.pnpu") as model:
    ranked = model.rerank("What causes the seasons on Earth?",
                          ["Earth's tilted axis changes how directly sunlight reaches each hemisphere.",
                           "A marathon is 42.195 kilometres long."], top_n=1)
    for item in ranked:
        print(item.index, item.relevance_score)
```

Or run the standalone example:

```bash
python examples/python/rerank_search.py
```

More in the [Python API](sdk/PYTHON_API.md) and [examples](examples/README.md).

## 5. OpenAI API

Rerank over HTTP in the Cohere / Jina format that RAG frameworks use (`POST /v1/rerank`; OpenAI has no rerank endpoint). Start the server on the device (the Web Demo in section 3 starts the same server when it is not running; if it is already running, skip this step):

```bash
sh openai/start.sh --model-file models/targets/pnpu/Qwen3-Reranker-0.6B-Q8_0.pnpu --port 7862
```

In a second terminal on the device, from the Demo root:

```bash
source .venv/bin/activate
```

```python
import json
import urllib.request

body = json.dumps({
    "model": "qwen3-reranker-0.6b",
    "query": "What causes the seasons on Earth?",
    "documents": [
        "Earth's tilted axis changes how directly sunlight reaches each hemisphere.",
        "A marathon is 42.195 kilometres long.",
    ],
    "top_n": 1,
}).encode()
req = urllib.request.Request(
    "http://localhost:7862/v1/rerank",
    data=body,
    headers={"Content-Type": "application/json"},
)
with urllib.request.urlopen(req, timeout=300) as resp:
    for item in json.load(resp)["results"]:
        print(item["index"], item["relevance_score"])
```

More in the [OpenAI API guide](openai/README.md): curl and Python examples, `top_n` and `return_documents`, RAG framework setup, and calls from other machines.

## Documentation

- [Model setup](docs/MODEL_SETUP.md): device requirements, targets, download and folder layout
- [Python API](sdk/PYTHON_API.md): every public class, method and parameter
- [C ABI](docs/C_ABI.md): native integration
- [Examples](examples/README.md): runnable Python examples
- [OpenAI API guide](openai/README.md): the rerank HTTP server, its examples and RAG framework setup
- [Runtime](sdk/RUNTIME_API.md): hardware settings for advanced use (CPU affinity, performance mode, NPU)

## License

See [LICENSING.md](LICENSING.md), [NOTICE](NOTICE) and [LICENSES](LICENSES/).
