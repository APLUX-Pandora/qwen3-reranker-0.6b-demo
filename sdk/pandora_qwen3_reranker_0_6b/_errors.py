"""SDK exceptions. Each has a read-only `category` (input, busy, closed, resource, authorization, backend,
internal, unsupported) that matches the C ABI error code, and a `code` (``"context_length_exceeded"`` or None)."""


class RerankerError(Exception):
    """Base class of the SDK's errors."""

    _category = "internal"

    def __init__(self, message, *, code=None):
        super().__init__(message)
        self._code = code

    @property
    def category(self):
        return self._category

    @property
    def code(self):
        return self._code


class InputError(RerankerError, ValueError):
    """Invalid input; a pair over max_input_tokens has code "context_length_exceeded"."""

    _category = "input"


class BusyError(RerankerError, RuntimeError):
    """Another call is running on this model."""

    _category = "busy"


class ClosedError(RerankerError, RuntimeError):
    """The model is closed."""

    _category = "closed"


class ResourceError(RerankerError, OSError):
    """The model folder, file or this device's target is missing or unreadable."""

    _category = "resource"


class AuthorizationError(RerankerError, PermissionError):
    """Aidlux LMS authorization failed."""

    _category = "authorization"


class BackendError(RerankerError, RuntimeError):
    """PNPU or Runtime failure."""

    _category = "backend"


class InternalError(RerankerError, RuntimeError):
    """Unexpected SDK error."""

    _category = "internal"


class UnsupportedFeatureError(RerankerError, NotImplementedError):
    """Unsupported backend, option, performance_mode or NPU device_id."""

    _category = "unsupported"


# C ABI code -> exception class (pandora_reranker.h)
BY_CODE = {1: InputError, 2: InputError, 3: ResourceError, 4: AuthorizationError, 5: BackendError,
           6: BusyError, 7: ClosedError, 8: InternalError, 9: UnsupportedFeatureError}
CONTEXT_LENGTH = 2
