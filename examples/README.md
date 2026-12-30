# Examples

## Overview

| Example | What it shows |
| --- | --- |
| [python/rerank_search.py](python/rerank_search.py) | Rerank twelve English and Chinese documents for one query and print the best five |

The documents and their ids for the Python example are in [data/search.json](data/search.json).

## Before you run

Complete [Install](../README.md#1-install) and [Get the model](../README.md#2-get-the-model). Run every command from the Demo root in the activated environment. Stop the Web Demo first; examples and the Web Demo share the NPU.

## Python examples

### rerank_search.py

Rerank twelve English and Chinese documents for one query using the encrypted `.pnpu` model and print the best five.

```bash
python examples/python/rerank_search.py
```

Output:

```text
Query: What causes the seasons on Earth?
1. astro-02    0.9983  地球自转轴倾斜约 23.5 度，南北半球在一年中轮流得到更直射的阳光，于是形成了四季。
2. astro-01    0.9979  Seasons happen because Earth's axis is tilted about 23.5 deg
3. astro-03    0.6448  Earth's distance from the Sun changes only slightly during i
4. astro-06    0.0146  The Moon goes through a full cycle of phases about every 29.
5. weather-05  0.0090  Monsoon seasons in South Asia follow a yearly reversal of th
```
