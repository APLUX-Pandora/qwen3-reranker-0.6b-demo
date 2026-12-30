"""Qwen3-Reranker-0.6B on Qualcomm NPUs (PNPU): rerank documents for a query."""
from ._errors import (AuthorizationError, BackendError, BusyError, ClosedError, InputError, InternalError,
                      RerankerError, ResourceError, UnsupportedFeatureError)
from ._model import RerankerModel, RerankOutput, RerankResult
from ._runtime import CpuOptions, PnpuOptions, Runtime, RuntimeNativeError

__version__ = "2.0.0"

__all__ = ["RerankerModel", "RerankResult", "RerankOutput", "Runtime", "CpuOptions", "PnpuOptions",
           "RuntimeNativeError", "RerankerError", "InputError", "BusyError", "ClosedError", "ResourceError",
           "AuthorizationError", "BackendError", "InternalError", "UnsupportedFeatureError", "__version__"]
