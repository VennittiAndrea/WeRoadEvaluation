"""Contextual fields (run, stage, trip...) attached to the log records of the current task."""

from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from contextvars import ContextVar
from types import MappingProxyType

_CONTEXT: ContextVar[Mapping[str, str]] = ContextVar("log_context", default=MappingProxyType({}))


@contextmanager
def log_context(**fields: str) -> Iterator[None]:
    """Add ``fields`` to the log context for the duration of the block.

    Nested blocks merge with the enclosing context, the inner value winning on
    a shared key. Tasks started inside the block inherit the context.
    """
    token = _CONTEXT.set(MappingProxyType({**_CONTEXT.get(), **fields}))
    try:
        yield
    finally:
        _CONTEXT.reset(token)


def current_log_context() -> Mapping[str, str]:
    """Return the fields of the current context as a read-only mapping."""
    return _CONTEXT.get()
