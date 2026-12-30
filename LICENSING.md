# Licensing

| Component | Terms |
| --- | --- |
| APLUX-authored Web Demo, OpenAI API server, examples, SDK Python package and public C header | [Apache-2.0](LICENSES/Apache-2.0.txt) |
| APLUX proprietary contributions in the compiled SDK library (`sdk/lib/libpandora_reranker.so`) | Pandora Model and SDK License Agreement ([English](LICENSES/Pandora-Model-SDK.en.txt), [中文](LICENSES/Pandora-Model-SDK.zh-CN.txt)), to the extent APLUX is entitled to license them |
| Bundled `pandora-runtime` and `pandora-openai` wheels (`sdk/wheels/`) | Apache-2.0; each wheel carries its own LICENSE and NOTICE |
| llama.cpp / ggml, statically linked into the SDK library (`sdk/lib/libpandora_reranker.so`) and 5-architecture DSP skels (`sdk/lib/pnpu/`) | MIT. See [llama-cpp-MIT.txt](LICENSES/llama-cpp-MIT.txt) |
| JSON for Modern C++ (nlohmann/json), compiled into the SDK library | MIT. See [nlohmann-json.txt](sdk/LICENSES/nlohmann-json.txt) |
| Qwen3-Reranker-0.6B model and tokenizer, supplied separately on Hugging Face | Apache-2.0 for the upstream model and tokenizer; the model repository's NOTICE covers the device-specific adaptations |
| Example texts (`examples/data/`, Web Demo examples) | APLUX-authored, Apache-2.0 |
| Packages installed by pip (`numpy`, `huggingface_hub`, `pandora-openai` dependencies) | Their own terms; not distributed with this repository |
| Aidlux LMS, FastRPC, driver and DSP firmware | Device prerequisites under their own terms |

See [NOTICE](NOTICE) for the attributions and [sdk/NOTICE](sdk/NOTICE) for the notices that ship with the installed SDK.
