"""ctypes binding of libpandora_reranker.so (C ABI in sdk/include/pandora_reranker.h)."""
import ctypes as C
import json
from pathlib import Path

import pandora_runtime

_LIB_DIR = Path(__file__).resolve().parent / "lib"


class Info(C.Structure):
    _fields_ = [("struct_size", C.c_uint32), ("max_input_tokens", C.c_uint32), ("max_concurrency", C.c_uint32),
                ("model_id", C.c_char_p), ("default_instruction", C.c_char_p)]


class Statistics(C.Structure):
    _fields_ = [("struct_size", C.c_uint32), ("pairs", C.c_uint32), ("prompt_tokens", C.c_uint64),
                ("failed_index", C.c_int64), ("failed_tokens", C.c_uint32), ("tokenize_ms", C.c_double),
                ("prefill_ms", C.c_double), ("score_ms", C.c_double), ("total_native_request_ms", C.c_double)]


_lib = None


def library():
    """The model library, loaded once after the Runtime library it links against."""
    global _lib
    if _lib is None:
        pandora_runtime.load_library()  # provides libpandora_runtime.so.5 by its installed path
        lib = C.CDLL(str(_LIB_DIR / "libpandora_reranker.so"))
        lib.pandora_reranker_version.restype = C.c_char_p
        lib.pandora_reranker_version.argtypes = []
        lib.pandora_reranker_last_error.restype = C.c_char_p
        lib.pandora_reranker_last_error.argtypes = []
        lib.pandora_reranker_create.restype = C.c_int
        lib.pandora_reranker_create.argtypes = [C.c_char_p, C.c_void_p, C.POINTER(C.c_void_p)]
        lib.pandora_reranker_create_ex.restype = C.c_int
        lib.pandora_reranker_create_ex.argtypes = [C.c_char_p, C.c_void_p, C.c_char_p, C.POINTER(C.c_void_p)]
        lib.pandora_reranker_get_info.restype = C.c_int
        lib.pandora_reranker_get_info.argtypes = [C.c_void_p, C.POINTER(Info)]
        lib.pandora_reranker_query_json.restype = C.c_int
        lib.pandora_reranker_query_json.argtypes = [C.c_void_p, C.POINTER(C.c_void_p)]
        lib.pandora_reranker_free_string.restype = None
        lib.pandora_reranker_free_string.argtypes = [C.c_void_p]
        lib.pandora_reranker_score.restype = C.c_int
        lib.pandora_reranker_score.argtypes = [C.c_void_p, C.c_char_p, C.c_size_t, C.POINTER(C.c_char_p),
                                               C.POINTER(C.c_char_p), C.POINTER(C.c_float), C.POINTER(Statistics)]
        lib.pandora_reranker_destroy.restype = C.c_int
        lib.pandora_reranker_destroy.argtypes = [C.POINTER(C.c_void_p)]
        _lib = lib
    return _lib


def last_error(lib):
    return (lib.pandora_reranker_last_error() or b"").decode("utf-8", "replace")


def take_json(lib, ptr):
    if not ptr.value:
        return {}
    try:
        raw = C.cast(ptr, C.c_char_p).value
        if raw is None:
            return {}
        return json.loads(raw.decode("utf-8"))
    finally:
        lib.pandora_reranker_free_string(ptr)
