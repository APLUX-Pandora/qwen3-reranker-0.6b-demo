# Model setup

## Device requirements

- A compatible Linux device with Aidlux LMS (`sudo lms check` returns true), drivers, DSP firmware and BSP/FastRPC support.
- Python 3.10–3.12 in the Demo environment (see [Install](../README.md#1-install)).
- The SDK includes its QNN runtime libraries. Do not install QNN separately or set QNN paths.
- About 1 GB of free memory while the model is loaded.

## Targets

Pick the folder for your device's SoC:

| SoC | Target folder |
| --- | --- |
| QCS8550 | `qcs8550_qnn248` |
| QCS9075 (IQ9) | `qcs9075_qnn248` |
| QCS8625 | `qcs8625_qnn248` |
| QCS8275 (IQ8) | `qcs8275_qnn248` |

To see which SoC a device has, run `cat /sys/devices/soc0/soc_id`: 603 is QCS8550, 676 QCS9075, 702 QCS8625 and 675 QCS8275. A QCS8275 device also accepts the `qcs8625_qnn248` folder.

## Download

From the Demo root, in the activated environment, download the shared resources once and then one target:

```bash
hf download APLUX-Pandora/Qwen3-Reranker-0.6B --local-dir models --exclude "targets/*" --exclude "media/*" --exclude README.md --exclude .gitattributes
hf download APLUX-Pandora/Qwen3-Reranker-0.6B --local-dir models --include "targets/<target-folder>/*"
```

Run `hf auth login` first if the repository is private. Keep one target per model folder: to switch devices, move the old `targets/` folder out or download into a new folder.

## Folder layout

After the download, `models/` looks like this:

```text
models/
├── models.json              resources, prompt template and targets
├── dialog.json              Genie configuration of the encoder
├── tokenizer.json
├── embedding.bin            token embedding table
├── score_head.bin           yes-minus-no scoring weights
├── prefix/
│   └── kv-cache.bin         cached state of the first template token
├── SHA256SUMS
├── NOTICE
├── LICENSES/
└── targets/
    └── qcs8550_qnn248/
        └── reranker.bin.aidem
```

The SDK reads `models.json`, checks that the shared resources and one complete target are present, and reports what is missing. `hf download` verifies each large file's checksum.

## Troubleshooting

| Message or symptom | What to do |
| --- | --- |
| `models.json not found in …` | Run the two `hf download` commands from the Demo root, or pass the folder you downloaded to. |
| `no complete target for this device (QCS…) …; found: …` | The folder holds another SoC's target. Download the target for this device from the table above. |
| `AuthorizationError` when loading | Run `sudo lms check`; activate Aidlux LMS until it returns true. |
| `InputError: document N: … tokens exceed max_input_tokens 8192` | Shorten that document, or split it into passages and rerank the passages. |
