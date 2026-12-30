"""Rerank API server for Qwen3-Reranker-0.6B on PNPU: POST /v1/rerank on port 7862."""
import argparse
from pathlib import Path

from pandora_openai import serve
from pandora_qwen3_reranker_0_6b import RerankerModel

ROOT = Path(__file__).resolve().parents[1]
MODEL_ID = "qwen3-reranker-0.6b"


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description="Serve Qwen3-Reranker-0.6B over POST /v1/rerank (Cohere / Jina format, default port 7862)."
    )
    parser.add_argument(
        "--model-file",
        type=Path,
        default=None,
        help="path to encrypted .pnpu model file (e.g. models/targets/pnpu/Qwen3-Reranker-0.6B-Q8_0.pnpu)",
    )
    parser.add_argument(
        "--load-threads",
        type=int,
        default=3,
        help="PNPU parallel loading thread count (default: 3, range: 1..16)",
    )
    async_group = parser.add_mutually_exclusive_group()
    async_group.add_argument(
        "--async-init",
        dest="async_init",
        action="store_true",
        default=True,
        help="enable parallel initialization on PNPU (default: enabled)",
    )
    async_group.add_argument(
        "--no-async-init",
        dest="async_init",
        action="store_false",
        help="disable parallel initialization on PNPU (serial 1-thread load)",
    )
    parser.add_argument("--host", default="0.0.0.0", help="listen address (default: 0.0.0.0)")
    parser.add_argument("--port", type=int, default=7862, help="listen port (default: 7862)")
    parser.add_argument("--api-key-file", type=Path, default=None, help="file holding the API key for remote callers")
    parser.add_argument("--tls-cert", type=Path, default=None, help="TLS certificate path")
    parser.add_argument("--tls-key", type=Path, default=None, help="TLS private key path")
    parser.add_argument("--store-dir", type=Path, default=ROOT / "run", help="runtime state directory (default: run)")
    args = parser.parse_args(argv)

    if args.model_file is None:
        parser.error(
            "--model-file is required (e.g. --model-file models/targets/pnpu/Qwen3-Reranker-0.6B-Q8_0.pnpu)"
        )
    if args.load_threads <= 0 or args.load_threads > 16:
        parser.error("--load-threads must be an integer in 1..16")
    return args


def main(argv=None):
    args = parse_args(argv)
    with RerankerModel.from_pretrained(
        args.model_file,
        async_init=args.async_init,
        load_threads=args.load_threads,
    ) as model:
        serve(
            model,
            model_id=MODEL_ID,
            host=args.host,
            port=args.port,
            api_key_file=args.api_key_file,
            tls_cert=str(args.tls_cert) if args.tls_cert else None,
            tls_key=str(args.tls_key) if args.tls_key else None,
            store_dir=args.store_dir,
        )


if __name__ == "__main__":
    main()
