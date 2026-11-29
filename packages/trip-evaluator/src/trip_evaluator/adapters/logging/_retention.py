"""Deletion of run log files older than the retention period."""

from datetime import datetime, timedelta
from pathlib import Path

LOG_FILE_PATTERN = "*.jsonl"


def delete_expired_logs(directory: Path, *, max_age: timedelta, now: datetime) -> list[Path]:
    """Delete the run logs in ``directory`` last modified before ``now - max_age``.

    Only files matching ``*.jsonl`` are considered. Returns the deleted paths.
    """
    if not directory.is_dir():
        return []
    cutoff = (now - max_age).timestamp()
    expired = sorted(
        path for path in directory.glob(LOG_FILE_PATTERN) if path.stat().st_mtime < cutoff
    )
    for path in expired:
        path.unlink()
    return expired
