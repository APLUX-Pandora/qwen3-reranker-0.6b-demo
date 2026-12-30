# Qwen3-Reranker-0.6B SDK

Loads Qwen3-Reranker-0.6B on the Qualcomm NPU with PNPU and scores how well each document answers a query.

## What's included

| Path | Content |
| --- | --- |
| `pandora_qwen3_reranker_0_6b/` | Python package (`from pandora_qwen3_reranker_0_6b import RerankerModel`) |
| `include/` | C headers (`pandora_reranker.h`, `pandora_runtime.h`) |
| `lib/` | Prebuilt native library (`libpandora_reranker.so`) and 5-architecture Hexagon HTP DSP skels under `lib/pnpu/` |
| `SHA256SUMS` | Checksums of the shipped files |

## Install

In your application's activated Python 3.10–3.12 environment, from the Demo root:

```bash
python -m pip install sdk/wheels/pandora_runtime-*.whl
python -m pip install ./sdk
```

The device must pass `sudo lms check`. The SDK does not install LMS or drivers and does not download models; see [Get the model](../README.md#2-get-the-model).

## Usage

```python
from pandora_qwen3_reranker_0_6b import RerankerModel

with RerankerModel.from_pretrained("models/targets/pnpu/Qwen3-Reranker-0.6B-Q8_0.pnpu") as model:
    ranked = model.rerank("What causes the seasons on Earth?",
                          ["Earth's tilted axis changes how directly sunlight reaches each hemisphere.",
                           "A marathon is 42.195 kilometres long."], top_n=1)
    for item in ranked:
        print(item.index, item.relevance_score)
```

## Documentation

- [Python API](PYTHON_API.md)
- [C ABI](../docs/C_ABI.md)
- [Examples](../examples/README.md)
- [Licensing](../LICENSING.md)
