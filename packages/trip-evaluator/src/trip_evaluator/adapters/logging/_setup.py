"""Installation of the console and file handlers on the root logger."""

import logging
import re
import sys
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import TextIO

from trip_evaluator.adapters.logging._formatting import (
    ConsoleFormatter,
    ContextFilter,
    JsonLinesFormatter,
    MaskingFormatter,
    SecretMasker,
)
from trip_evaluator.adapters.logging._retention import delete_expired_logs

_SAFE_RUN_ID = re.compile(r"^[A-Za-z0-9_-]+$")
_OWNED_MARKER = "_trip_evaluator_owned"


@dataclass(frozen=True)
class LoggingSettings:
    """Where and how much to log for one run (requirements NFR-9)."""

    run_id: str
    directory: Path
    console_level: str = "INFO"
    file_level: str = "DEBUG"
    retention: timedelta = field(default=timedelta(days=30))

    def __post_init__(self) -> None:
        """Reject values that would misplace the log file or break filtering.

        Raises:
            ValueError: the run id is not a plain file name, or a level is unknown.
        """
        if not _SAFE_RUN_ID.match(self.run_id):
            msg = f"run_id must contain only letters, digits, '-' and '_': {self.run_id!r}"
            raise ValueError(msg)
        for level in (self.console_level, self.file_level):
            if level not in logging.getLevelNamesMapping():
                msg = f"unknown log level {level!r}"
                raise ValueError(msg)


def configure_logging(
    settings: LoggingSettings,
    *,
    masker: SecretMasker | None = None,
    console_stream: TextIO | None = None,
    now: datetime | None = None,
) -> Path:
    """Send all records to the console and to ``<directory>/<run_id>.jsonl``.

    Replaces the handlers installed by a previous call, so it is safe to call
    once per run. Library loggers need no setup: they propagate to the root.
    Returns the path of the run's log file.
    """
    settings.directory.mkdir(parents=True, exist_ok=True)
    delete_expired_logs(
        settings.directory, max_age=settings.retention, now=now or datetime.now(UTC)
    )
    masker = masker or SecretMasker()
    root = logging.getLogger()
    _remove_owned_handlers(root)

    log_file = settings.directory / f"{settings.run_id}.jsonl"
    handlers: list[tuple[logging.Handler, str, logging.Formatter]] = [
        (logging.StreamHandler(console_stream or sys.stderr), settings.console_level,
         ConsoleFormatter()),
        (logging.FileHandler(log_file, encoding="utf-8"), settings.file_level,
         JsonLinesFormatter()),
    ]  # fmt: skip
    for handler, level, formatter in handlers:
        handler.setLevel(level)
        handler.addFilter(ContextFilter())
        handler.setFormatter(MaskingFormatter(formatter, masker))
        setattr(handler, _OWNED_MARKER, True)
        root.addHandler(handler)

    levels = logging.getLevelNamesMapping()
    root.setLevel(min(levels[settings.console_level], levels[settings.file_level]))
    return log_file


def _remove_owned_handlers(root: logging.Logger) -> None:
    for handler in [h for h in root.handlers if getattr(h, _OWNED_MARKER, False)]:
        root.removeHandler(handler)
        handler.close()
