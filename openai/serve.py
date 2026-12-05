"""Rerank API server for Qwen3-Reranker-0.6B: POST /v1/rerank (Cohere / Jina format) on port 7862.

Run from the Demo root with `sh openai/start.sh`. Clients on this device use http://localhost:7862 without a key;
other machines use HTTPS with the API key from --api-key-file (see openai/README.md).
"""
import argparse
from pathlib import Path

from pandora_openai import serve
from pandora_qwen3_reranker_0_6b import RerankerModel

ROOT = Path(__file__).resolve().parents[1]
MODEL_ID = "qwen3-reranker-0.6b"


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--model-dir", default=str(ROOT / "models"), help="model folder (default: models)")
    parser.add_argument("--host", default="0.0.0.0", help="listen address (default: all interfaces)")
    parser.add_argument("--port", type=int, default=7862, help="port (default: 7862)")
    parser.add_argument("--api-key-file", help="file holding the API key that other machines must send")
    args = parser.parse_args()
    with RerankerModel.from_pretrained(args.model_dir) as model:
        serve(model, model_id=MODEL_ID, host=args.host, port=args.port, api_key_file=args.api_key_file,
              store_dir=ROOT / "run")


if __name__ == "__main__":
    main()
