"""Filters and formatters shared by the console and the file handlers."""

import json
import logging
from datetime import UTC, datetime
from typing import override

from trip_evaluator.application.log_context import current_log_context

MASK = "***"
MIN_SECRET_LENGTH = 4


class SecretMasker:
    """Replaces registered secrets with ``***`` in any text."""

    def __init__(self) -> None:
        """Start with no secrets."""
        self._secrets: list[str] = []

    def register(self, secret: str) -> None:
        """Mask ``secret`` from now on.

        Raises:
            ValueError: ``secret`` is too short to mask without corrupting other text.
        """
        if len(secret) < MIN_SECRET_LENGTH:
            msg = f"a secret must have at least {MIN_SECRET_LENGTH} characters"
            raise ValueError(msg)
        # Longest first, so a secret containing another is masked whole.
        self._secrets = sorted({*self._secrets, secret}, key=len, reverse=True)

    def mask(self, text: str) -> str:
        """Return ``text`` with every registered secret replaced."""
        for secret in self._secrets:
            text = text.replace(secret, MASK)
        return text


class ContextFilter(logging.Filter):
    """Copies the current log context onto each record as ``record.context``."""

    @override
    def filter(self, record: logging.LogRecord) -> bool:
        record.context = dict(current_log_context())
        return True


class ConsoleFormatter(logging.Formatter):
    """``time LEVEL logger [key=value ...]: message`` for people reading a terminal."""

    def __init__(self) -> None:
        """Use the console layout."""
        super().__init__("%(asctime)s %(levelname)-8s %(name)s%(context_text)s: %(message)s")

    @override
    def format(self, record: logging.LogRecord) -> str:
        context: dict[str, str] = getattr(record, "context", {})
        pairs = " ".join(f"{key}={value}" for key, value in context.items())
        record.context_text = f" [{pairs}]" if pairs else ""
        return super().format(record)


class JsonLinesFormatter(logging.Formatter):
    """One JSON object per record, on one line, for machines and later analysis."""

    @override
    def format(self, record: logging.LogRecord) -> str:
        entry: dict[str, object] = {
            "time": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "context": getattr(record, "context", {}),
        }
        if record.exc_info:
            entry["exception"] = self.formatException(record.exc_info)
        if record.stack_info:
            entry["stack"] = self.formatStack(record.stack_info)
        return json.dumps(entry, ensure_ascii=False, default=str)


class MaskingFormatter(logging.Formatter):
    """Wraps a formatter and masks secrets in its final text, tracebacks included."""

    def __init__(self, inner: logging.Formatter, masker: SecretMasker) -> None:
        """Mask the output of ``inner`` with ``masker``."""
        super().__init__()
        self._inner = inner
        self._masker = masker

    @override
    def format(self, record: logging.LogRecord) -> str:
        return self._masker.mask(self._inner.format(record))
