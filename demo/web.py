import argparse
import json
import os
import re
import signal
import subprocess
import sys
import time
from contextlib import ExitStack, contextmanager
from functools import partial
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Condition, Lock
from time import perf_counter
from urllib.parse import urlparse
import urllib.error
import urllib.request

from .documents import DOCUMENTS

_STATIC = Path(__file__).with_name("static")
_ASSETS = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/static/style.css": ("style.css", "text/css; charset=utf-8"),
    "/static/demo.js": ("demo.js", "text/javascript; charset=utf-8"),
    "/static/logo.png": ("logo.png", "image/png"),
    "/static/pandora-mark.svg": ("pandora-mark.svg", "image/svg+xml"),
}
_DEFAULT_API_BASE = "http://127.0.0.1:7862/v1"
_WARMUP_QUERY = "如何取消推理？"
_MAX_TEXT_BYTES = 128 * 1024
_MAX_JSON_BYTES = 12 * _MAX_TEXT_BYTES + 1024
_MAX_DOCUMENTS = 200
_MAX_TITLE = 80
_SNIPPET_LENGTH = 240
_TOO_LONG = re.compile(r"document (\d+): (\d+) tokens exceed max_input_tokens (\d+)")


def _text(fields, name, *, required=True, max_bytes=_MAX_TEXT_BYTES):
    text = fields.get(name, "")
    if not isinstance(text, str):
        raise ValueError("Enter text.")
    try:
        size = len(text.encode("utf-8"))
    except UnicodeError as error:
        raise ValueError("Enter valid UTF-8 text.") from error
    if size > max_bytes:
        raise ValueError("Each text input must be 128 KiB or smaller.")
    text = text.strip()
    if required and not text:
        raise ValueError("Fill in the required text.")
    return text


# soc_id values of the supported devices, as in the native library's target table.
_CHIPS = {603: "QCS8550", 702: "QCS8625", 675: "QCS8275", 676: "QCS9075"}


def _chip():
    try:
        soc_id = int(Path("/sys/devices/soc0/soc_id").read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        return "Unknown chip"
    return _CHIPS.get(soc_id, f"soc_id {soc_id}")


def _origin(api_base):
    parsed = urlparse(api_base)
    return f"{parsed.scheme}://{parsed.netloc}", parsed


def _health_ok(origin):
    try:
        with urllib.request.urlopen(f"{origin}/health", timeout=2) as resp:
            if resp.status == 200:
                data = json.loads(resp.read().decode("utf-8"))
                return data.get("status") == "ok"
    except (OSError, ValueError, urllib.error.URLError):
        return False
    return False


def _call(api_base, path, body=None, timeout=600):
    """Call the rerank API; a 4xx answer becomes ValueError with the API's message, anything else RuntimeError."""
    data = None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(api_base.rstrip("/") + path, data=data,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        try:
            message = json.loads(error.read().decode("utf-8"))["error"]["message"]
        except (ValueError, KeyError, TypeError):
            message = f"HTTP {error.code}"
        if 400 <= error.code < 500:
            raise ValueError(message) from error
        raise RuntimeError(message) from error
    except (OSError, ValueError, urllib.error.URLError) as error:
        raise RuntimeError(f"The rerank API at {api_base} is not reachable: {error}") from error


def _stop(proc):
    """Stop the API server this Demo started, with its whole process group (Ctrl+C first, then kill)."""
    if proc.poll() is None:
        os.killpg(proc.pid, signal.SIGINT)
        try:
            proc.wait(timeout=15)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            proc.wait(timeout=5)


_DEFAULT_PNPU_MODEL = Path("models/targets/pnpu/Qwen3-Reranker-0.6B-Q8_0.pnpu")


@contextmanager
def _ensure_api_server(api_base, *, model_file=None, async_init=None, load_threads=None, timeout=180.0):
    """Reuse an already-running rerank API server, or start local openai/serve.py and stop it on exit.

    Yields the model load time in seconds, or None when an existing server is reused.
    """
    origin, parsed = _origin(api_base)
    if _health_ok(origin):
        yield None
        return

    if parsed.hostname not in ("127.0.0.1", "localhost", "::1"):
        raise RuntimeError(f"Rerank API server at {api_base} is not reachable.")

    serve_py = Path(__file__).resolve().parents[1] / "openai" / "serve.py"
    port = parsed.port or 7862
    mf = model_file if model_file is not None else _DEFAULT_PNPU_MODEL
    cmd = [
        sys.executable, str(serve_py),
        "--host", "127.0.0.1",
        "--port", str(port),
        "--model-file", str(mf),
    ]
    if async_init is False:
        cmd.append("--no-async-init")
    elif async_init is True:
        cmd.append("--async-init")
    if load_threads is not None:
        cmd.extend(["--load-threads", str(load_threads)])
    started = perf_counter()
    proc = subprocess.Popen(cmd, start_new_session=True)
    try:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if proc.poll() is not None:
                raise RuntimeError(f"Local rerank API server exited early with code {proc.returncode}.")
            if _health_ok(origin):
                break
            time.sleep(0.25)
        else:
            raise RuntimeError(f"Timed out waiting for rerank API server at {origin}/health.")
        yield perf_counter() - started
    finally:
        _stop(proc)


class Demo:
    def __init__(self, api_base, info, load_s):
        self.api_base = api_base
        self.model_id = info["id"]
        self.capabilities = info["capabilities"]
        self.lock = Lock()
        self.chip = _chip()
        self.load_s = load_s
        self.documents = tuple({"title": title, "text": text} for title, text in DOCUMENTS)

        # Score one pair before serving requests so the first page request is not the first rerank.
        result = self._rerank(_WARMUP_QUERY, [self.documents[0]["text"]], None, None)
        self.first_rerank_ms = result["score_ms"]

    def _rerank(self, query, texts, instruction, top_n):
        body = {"model": self.model_id, "query": query, "documents": texts, "timings": True}
        if instruction:
            body["instruction"] = instruction
        if top_n is not None:
            body["top_n"] = top_n
        started = perf_counter()
        resp = _call(self.api_base, "/rerank", body)
        elapsed_ms = (perf_counter() - started) * 1000.0
        timings = resp.get("timings") or {}
        score_ms = timings.get("score_ms")
        return {
            "results": resp["results"],
            "score_ms": float(score_ms) if score_ms is not None else elapsed_ms,
            "input_tokens": int((resp.get("usage") or {}).get("prompt_tokens", 0)),
        }

    def library(self):
        return {
            "chip": self.chip, "load_s": self.load_s, "first_rerank_ms": self.first_rerank_ms,
            "max_input_tokens": self.capabilities["max_input_tokens"],
            "default_instruction": self.capabilities.get("default_instruction", ""),
            "documents": self.documents, "limit": _MAX_DOCUMENTS,
        }

    def rerank(self, fields):
        query = _text(fields, "query")
        instruction = _text(fields, "instruction", required=False)
        ids = fields.get("documents")
        if (not isinstance(ids, list) or not ids
                or not all(isinstance(i, int) and not isinstance(i, bool) for i in ids)):
            raise ValueError("Select at least one document.")
        if len(set(ids)) != len(ids) or not all(0 <= i < len(self.documents) for i in ids):
            raise ValueError("The document selection is out of date. Refresh the page.")
        top_n = fields.get("top_n")
        if top_n is not None and (isinstance(top_n, bool) or not isinstance(top_n, int) or top_n < 1):
            raise ValueError("Top N must be a whole number of 1 or more.")
        selected = [self.documents[i] for i in ids]
        try:
            output = self._rerank(query, [d["text"] for d in selected], instruction or None, top_n)
        except ValueError as error:
            match = _TOO_LONG.search(str(error))
            if match is None:
                raise
            position, tokens, limit = (int(value) for value in match.groups())
            title = selected[position]["title"] if position < len(selected) else f"Document {position + 1}"
            raise ValueError(
                f"“{title}” is too long: the query and this document come to {tokens} tokens, "
                f"over the {limit}-token limit for each query-document pair. "
                "Shorten the query or clear this document's checkbox."
            ) from error
        results = []
        for rank, row in enumerate(output["results"], start=1):
            document = selected[row["index"]]
            text = document["text"]
            snippet = text[:_SNIPPET_LENGTH] + ("…" if len(text) > _SNIPPET_LENGTH else "")
            score = min(max(float(row["relevance_score"]), 0.0), 1.0)
            results.append({"rank": rank, "title": document["title"], "snippet": snippet, "score": score})
        count = len(selected)
        return {
            "results": results,
            "timing": {
                "score_ms": output["score_ms"], "documents": count,
                "average_ms": output["score_ms"] / count, "input_tokens": output["input_tokens"],
            },
        }

    def add_document(self, fields):
        if len(self.documents) >= _MAX_DOCUMENTS:
            raise ValueError("The document library is full (200 documents).")
        text = _text(fields, "text")
        title = _text(fields, "title", required=False)
        if len(title) > _MAX_TITLE:
            raise ValueError("The document title must be 80 characters or fewer.")
        document = {"title": title or text.split("\n", 1)[0][:_MAX_TITLE], "text": text}
        self.documents += (document,)
        return {"id": len(self.documents) - 1, "document": document, "count": len(self.documents),
                "limit": _MAX_DOCUMENTS}


class RerankServer(ThreadingHTTPServer):
    def __init__(self, address, handler):
        self._requests = Condition()
        self._active_requests = 0
        self._stopping = False
        super().__init__(address, handler)

    @contextmanager
    def inference_request(self):
        with self._requests:
            admitted = not self._stopping
            if admitted:
                self._active_requests += 1
        try:
            yield admitted
        finally:
            if admitted:
                with self._requests:
                    self._active_requests -= 1
                    self._requests.notify_all()

    def server_close(self):
        with self._requests:
            self._stopping = True
        super().server_close()
        with self._requests:
            self._requests.wait_for(lambda: self._active_requests == 0)


class RerankHandler(BaseHTTPRequestHandler):
    timeout = 10

    def __init__(self, *args, demo):
        self.demo = demo
        super().__init__(*args)

    def _reply(self, body, content_type, status=HTTPStatus.OK):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'",
        )
        self.end_headers()
        self.wfile.write(body)

    def _json(self, data, status=HTTPStatus.OK):
        self._reply(json.dumps(data, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8", status)

    def do_GET(self):
        if self.path == "/api/library":
            with self.demo.lock:
                data = self.demo.library()
            self._json(data)
        elif self.path in _ASSETS:
            filename, content_type = _ASSETS[self.path]
            self._reply((_STATIC / filename).read_bytes(), content_type)
        else:
            self.send_error(HTTPStatus.NOT_FOUND)

    def do_POST(self):
        actions = {
            "/api/rerank": self.demo.rerank,
            "/api/documents": self.demo.add_document,
        }
        action = actions.get(self.path)
        if action is None:
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        origin = self.headers.get("Origin")
        if origin and origin != f"http://{self.headers.get('Host')}":
            self._json({"error": "Submit the request from the demo page."}, HTTPStatus.FORBIDDEN)
            return
        try:
            if self.headers.get_content_type() != "application/json":
                raise ValueError
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= _MAX_JSON_BYTES:
                raise ValueError
            fields = json.loads(self.rfile.read(size).decode("utf-8"))
            if not isinstance(fields, dict):
                raise ValueError
        except (ValueError, RecursionError):
            self._json({"error": "The request format is invalid or the input is too long."}, HTTPStatus.BAD_REQUEST)
            return

        with self.server.inference_request() as admitted:
            if not admitted:
                self._json({"error": "The demo is shutting down."}, HTTPStatus.SERVICE_UNAVAILABLE)
                return
            try:
                with self.demo.lock:
                    data = action(fields)
            except ValueError as error:
                self._json({"error": str(error)}, HTTPStatus.BAD_REQUEST)
            except (OSError, RuntimeError) as error:
                print(f"Reranking failed: {error}", file=sys.stderr)
                self._json({"error": "Reranking failed. Check the server log."}, HTTPStatus.SERVICE_UNAVAILABLE)
            else:
                self._json(data)


def _interrupt(_signum, _frame):
    raise KeyboardInterrupt


def main():
    parser = argparse.ArgumentParser(description="Run the Qwen3 Reranker Web Demo (via the rerank API).")
    parser.add_argument("--host", default="127.0.0.1", help="address to listen on")
    parser.add_argument("--port", type=int, default=7863)
    parser.add_argument("--model-file", type=Path, default=None,
                        help="path to encrypted .pnpu model file")
    parser.add_argument("--load-threads", type=int, default=None, help="PNPU loading threads (1..16)")
    async_group = parser.add_mutually_exclusive_group()
    async_group.add_argument("--async-init", dest="async_init", action="store_true", default=None)
    async_group.add_argument("--no-async-init", dest="async_init", action="store_false")
    parser.add_argument("--api-base", default=_DEFAULT_API_BASE,
                        help=f"rerank API base URL (default: {_DEFAULT_API_BASE})")
    args = parser.parse_args()

    if args.load_threads is not None and (args.load_threads <= 0 or args.load_threads > 16):
        parser.error("--load-threads must be an integer in 1..16")

    # SIGTERM and Ctrl+C both unwind the ExitStack, which stops an API server this Demo started.
    previous = signal.signal(signal.SIGTERM, _interrupt)
    try:
        with ExitStack() as stack:
            load_s = stack.enter_context(_ensure_api_server(
                args.api_base,
                model_file=args.model_file,
                async_init=args.async_init,
                load_threads=args.load_threads,
            ))
            info = _call(args.api_base, "/edge_extension/model", timeout=10)
            demo = Demo(args.api_base, info, load_s)
            handler = partial(RerankHandler, demo=demo)
            server = stack.enter_context(RerankServer((args.host, args.port), handler))
            print(f"Reranker demo is listening at http://{args.host}:{server.server_port}/ (API: {args.api_base})",
                  flush=True)
            server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        signal.signal(signal.SIGTERM, previous)


if __name__ == "__main__":
    main()
