"""Qwen3-Reranker-0.6B on the Qualcomm NPU: rerank documents for a query."""
from ._errors import (AuthorizationError, BackendError, BusyError, ClosedError, InputError, InternalError,
                      RerankerError, ResourceError)
from ._model import RerankerModel, RerankOutput, RerankResult
from ._runtime import CpuOptions, QnnOptions, Runtime, RuntimeNativeError

__version__ = "1.0.0"

__all__ = ["RerankerModel", "RerankResult", "RerankOutput", "Runtime", "CpuOptions", "QnnOptions",
           "RuntimeNativeError", "RerankerError", "InputError", "BusyError", "ClosedError", "ResourceError",
           "AuthorizationError", "BackendError", "InternalError", "__version__"]
