"""RerankerModel: score query-document pairs with Qwen3-Reranker-0.6B on the NPU."""
import ctypes as C
import os
import threading
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Mapping, Tuple

import numpy as np

from . import _errors, _native
from ._runtime import Runtime

_STAT_KEYS = ("pairs", "prompt_tokens", "tokenize_ms", "prefill_ms", "score_ms", "total_native_request_ms")


@dataclass(frozen=True)
class RerankResult:
    """One ranked document: its position in the input list and its relevance score in (0, 1)."""

    index: int
    relevance_score: float


@dataclass(frozen=True)
class RerankOutput:
    """Ranked results with the token count and native timings of the call."""

    results: Tuple[RerankResult, ...]
    prompt_tokens: int
    statistics: Mapping = field(default_factory=lambda: MappingProxyType({}), repr=False)


def _text(value, what):
    if not isinstance(value, str):
        raise _errors.InputError("%s must be a string" % what)
    try:
        data = value.encode("utf-8")
    except UnicodeEncodeError:
        raise _errors.InputError("%s is not valid Unicode text" % what) from None
    if b"\0" in data:
        raise _errors.InputError("%s must not contain NUL characters" % what)
    return data


# "Blank" as in the C ABI (C isspace): empty or only ASCII spaces, tabs and line breaks.
_BLANK = " \t\n\v\f\r"


def _query(value, what):
    if not isinstance(value, str) or not value.strip(_BLANK):
        raise _errors.InputError("%s must be a non-empty string" % what)
    return _text(value, what)


class RerankerModel:
    """Qwen3-Reranker-0.6B. Load with `from_pretrained`; release with `close()` or a `with` block."""

    def __init__(self):
        raise TypeError("Use RerankerModel.from_pretrained(model_dir)")

    @classmethod
    def from_pretrained(cls, model_dir, *, runtime=None):
        """Load the model folder downloaded from Hugging Face (models.json, shared files and this device's
        target). runtime: None for the default hardware settings, or a Runtime (see RUNTIME_API.md)."""
        if not isinstance(model_dir, (str, os.PathLike)):
            raise _errors.InputError("model_dir must be a path")
        if runtime is not None and not isinstance(runtime, Runtime):
            raise _errors.InputError("runtime must be a Runtime or None")
        path = os.fspath(model_dir)
        if not isinstance(path, str) or not path:
            raise _errors.InputError("model_dir must be a non-empty path")
        lib = _native.library()
        handle = C.c_void_p()
        encoded = os.fsencode(os.path.abspath(path))
        if runtime is None:
            rc = lib.pandora_reranker_create(encoded, None, C.byref(handle))
        else:
            with runtime.borrow_handle() as native:  # the model takes its own reference
                rc = lib.pandora_reranker_create(encoded, native, C.byref(handle))
        if rc:
            raise _errors.BY_CODE.get(rc, _errors.InternalError)(_native.last_error(lib))
        self = object.__new__(cls)
        self._lib = lib
        self._handle = handle
        self._lock = threading.Lock()
        self._runtime = runtime
        info = _native.Info(struct_size=C.sizeof(_native.Info))
        self._check(lib.pandora_reranker_get_info(handle, C.byref(info)))
        self._max_input_tokens = int(info.max_input_tokens)
        self._capabilities = MappingProxyType({
            "model_id": info.model_id.decode("utf-8"),
            "inputs": ("text",),
            "max_input_tokens": self._max_input_tokens,
            "default_instruction": info.default_instruction.decode("utf-8"),
            "score_range": (0.0, 1.0),
            "encoding_statistics": True,
            "max_concurrency": int(info.max_concurrency),
        })
        return self

    @property
    def capabilities(self):
        """Read-only mapping: inputs, max_input_tokens, default_instruction, score_range, encoding_statistics,
        max_concurrency and model_id."""
        return self._capabilities

    def rerank(self, query, documents, *, instruction=None, top_n=None):
        """Documents ranked by relevance to the query, best first, as a tuple of RerankResult."""
        return self.rerank_with_metadata(query, documents, instruction=instruction, top_n=top_n).results

    def rerank_with_metadata(self, query, documents, *, instruction=None, top_n=None):
        """Same as rerank, returning RerankOutput(results, prompt_tokens, statistics)."""
        query_bytes = _query(query, "query")
        if isinstance(documents, (str, bytes)) or not isinstance(documents, (list, tuple)) or not documents:
            raise _errors.InputError("documents must be a non-empty list of strings")
        if top_n is not None and (type(top_n) is not int or top_n < 1):
            raise _errors.InputError("top_n must be a positive integer or None")
        docs = [_text(d, "documents[%d]" % i) for i, d in enumerate(documents)]
        scores, stats = self._score([query_bytes] * len(docs), docs, instruction, "document")
        order = sorted(range(len(docs)), key=lambda i: (-float(scores[i]), i))
        if top_n is not None:
            order = order[:top_n]
        results = tuple(RerankResult(i, float(scores[i])) for i in order)
        return RerankOutput(results, int(stats["prompt_tokens"]), stats)

    def score(self, pairs, *, instruction=None):
        """Relevance scores of (query, document) pairs, in input order: float32 NumPy array, shape (N,)."""
        if not isinstance(pairs, (list, tuple)) or not pairs:
            raise _errors.InputError("pairs must be a non-empty list of (query, document) pairs")
        queries, docs = [], []
        for i, pair in enumerate(pairs):
            if not isinstance(pair, (list, tuple)) or len(pair) != 2:
                raise _errors.InputError("pairs[%d] must be a (query, document) pair" % i)
            queries.append(_query(pair[0], "pairs[%d] query" % i))
            docs.append(_text(pair[1], "pairs[%d] document" % i))
        return self._score(queries, docs, instruction, "pair")[0]

    def _score(self, queries, docs, instruction, item):
        if instruction is not None:
            if not isinstance(instruction, str) or not instruction.strip(_BLANK):
                raise _errors.InputError("instruction must be a non-empty string or None")
            instruction = _text(instruction, "instruction")
        n = len(docs)
        scores = np.empty(n, dtype=np.float32)
        stats = _native.Statistics(struct_size=C.sizeof(_native.Statistics))
        with self._lock:
            handle = self._live()
            rc = self._lib.pandora_reranker_score(
                handle, instruction, n, (C.c_char_p * n)(*queries), (C.c_char_p * n)(*docs),
                scores.ctypes.data_as(C.POINTER(C.c_float)), C.byref(stats))
        if rc:
            message = _native.last_error(self._lib)
            if stats.failed_index >= 0:
                message = "%s %d: %s" % (item, stats.failed_index, message)
            cls = _errors.BY_CODE.get(rc, _errors.InternalError)
            raise cls(message, code="context_length_exceeded" if rc == _errors.CONTEXT_LENGTH else None)
        return scores, MappingProxyType({k: (int(getattr(stats, k)) if k in ("pairs", "prompt_tokens")
                                             else float(getattr(stats, k))) for k in _STAT_KEYS})

    def _live(self):
        if not self._handle.value:
            raise _errors.ClosedError("the model is closed")
        return self._handle

    def _check(self, rc):
        if rc:
            raise _errors.BY_CODE.get(rc, _errors.InternalError)(_native.last_error(self._lib))

    def close(self):
        """Release the model. Waits for a running call; safe to call twice. Results stay valid."""
        with self._lock:
            if self._handle.value:
                self._check(self._lib.pandora_reranker_destroy(C.byref(self._handle)))
            self._runtime = None

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def __del__(self):
        handle = getattr(self, "_handle", None)
        if handle is not None and handle.value:
            self._lib.pandora_reranker_destroy(C.byref(handle))

    def __repr__(self):
        state = "closed" if not self._handle.value else "open"
        return "<RerankerModel %s %s>" % (self._capabilities["model_id"], state)
