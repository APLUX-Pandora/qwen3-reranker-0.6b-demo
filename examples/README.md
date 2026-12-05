# Examples

## Overview

| Example | What it shows |
| --- | --- |
| [python/rerank_search.py](python/rerank_search.py) | Rerank twelve English and Chinese documents for one query and print the best five |
| [c/rerank.c](c/rerank.c) | Score three documents with the C ABI and print them best first |

The documents and their ids for the Python example are in [data/search.json](data/search.json).

## Before you run

Complete [Install](../README.md#1-install) and [Get the model](../README.md#2-get-the-model). Run every command from the Demo root in the activated environment. Stop the Web Demo first; examples and the Web Demo share the NPU.

## Python examples

### rerank_search.py

Rerank twelve English and Chinese documents for one query and print the best five.

```bash
python examples/python/rerank_search.py
```

Output:

```text
Query: What causes the seasons on Earth?
1. astro-01    0.9989  Seasons happen because Earth's axis is tilted about 23.5 deg
2. astro-02    0.9943  地球自转轴倾斜约 23.5 度，南北半球在一年中轮流得到更直射的阳光，于是形成了四季。
3. astro-03    0.8876  Earth's distance from the Sun changes only slightly during i
4. astro-04    0.0346  At mid latitudes, summer days are longer than winter days, s
5. calendar-08 0.0234  A leap year adds one day to February every four years to kee
```

## C example

### rerank.c

Score three documents with the C ABI and print them best first.

Build against the headers and prebuilt library in `sdk/`:

```bash
runtime_dir=$(python -c "import pathlib,pandora_runtime; print(pathlib.Path(pandora_runtime.__file__).parent)")
cc -std=c99 -Wall -Wextra -Werror -I sdk/include examples/c/rerank.c -L sdk/lib -L"$runtime_dir" -Wl,--no-as-needed -l:libpandora_runtime.so.5 -Wl,--as-needed -Wl,-rpath,"$runtime_dir" -lpandora_reranker -Wl,-rpath,'$ORIGIN/../../sdk/lib' -o examples/c/rerank
examples/c/rerank models
```

Output:

```text
Query: What causes the seasons on Earth?
1. 0.9987  Seasons happen because Earth's axis is tilted, so each hemisphere receives more direct sunlight for part of the year.
2. 0.0029  Ocean tides are caused mainly by the Moon's gravity pulling on the water.
3. 0.0000  A marathon is 42.195 kilometres long.
Tokens: 285
```

See [C ABI](../docs/C_ABI.md) for ownership and error handling.
