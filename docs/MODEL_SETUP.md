# Model setup

## Device requirements

- A compatible Linux device with Aidlux LMS (`sudo lms check` returns true), drivers, DSP firmware and BSP/FastRPC support.
- Python 3.10–3.12 in the Demo environment (see [Install](../README.md#1-install)).
- The SDK bundles its PNPU runtime and Hexagon HTP DSP skels. No separate runtime installation or path configuration is required.
- About 1 GB of free memory while the model is loaded.

## Targets

A single universal encrypted `.pnpu` package covers all supported SoCs (QCS6490 is not supported):

| SoC | Target file | Quantization | Size |
| --- | --- | --- | --- |
| QCS8550 | `targets/pnpu/Qwen3-Reranker-0.6B-Q8_0.pnpu` | Q8_0 | 610 MiB |
| QCS9075 (IQ9) | `targets/pnpu/Qwen3-Reranker-0.6B-Q8_0.pnpu` | Q8_0 | 610 MiB |
| QCS8625 | `targets/pnpu/Qwen3-Reranker-0.6B-Q8_0.pnpu` | Q8_0 | 610 MiB |
| QCS8275 (IQ8) | `targets/pnpu/Qwen3-Reranker-0.6B-Q8_0.pnpu` | Q8_0 | 610 MiB |

To see which SoC a device has, run `cat /sys/devices/soc0/soc_id`: 603 is QCS8550, 676 QCS9075, 702 QCS8625 and 675 QCS8275.

## Download

From the Demo root, in the activated environment, download the encrypted `.pnpu` package (run `hf auth login` first if the repository is private):

```bash
hf download APLUX-Pandora/Qwen3-Reranker-0.6B --local-dir models --include "targets/pnpu/Qwen3-Reranker-0.6B-Q8_0.pnpu"
```

## Folder layout

After the download, the model file is at:

```text
models/
└── targets/
    └── pnpu/
        └── Qwen3-Reranker-0.6B-Q8_0.pnpu
```

Pass the `.pnpu` file path explicitly via `RerankerModel.from_pretrained("models/targets/pnpu/Qwen3-Reranker-0.6B-Q8_0.pnpu")` (Python SDK) or `--model-file models/targets/pnpu/Qwen3-Reranker-0.6B-Q8_0.pnpu` (OpenAI API server and Web Demo). The SDK requires encrypted `.pnpu` packages verified with live Aidlux LMS authorization and rejects unencrypted weight files or tampered packages.

## Troubleshooting

| Message or symptom | What to do |
| --- | --- |
| `PNPU model file not found: …` | Run the `hf download` command above from the Demo root, or pass the path to your downloaded `.pnpu` file. |
| Unsupported model file format or tampered `.pnpu` rejected | Download the encrypted `.pnpu` package from `APLUX-Pandora/Qwen3-Reranker-0.6B`. |
| `AuthorizationError` when loading | Run `sudo lms check`; activate Aidlux LMS until it returns true. |
| `InputError: document N: … tokens exceed max_input_tokens 8192` | Shorten that document, or split it into passages and rerank the passages. |
