import asyncio
import io
import json
import logging
import os
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from trip_evaluator.adapters.logging import (
    LoggingSettings,
    SecretMasker,
    configure_logging,
    delete_expired_logs,
)
from trip_evaluator.application.log_context import log_context

NOW = datetime(2026, 12, 1, 12, 0, tzinfo=UTC)


@pytest.fixture(autouse=True)
def _restore_root_logger() -> Iterator[None]:
    root = logging.getLogger()
    handlers, level = root.handlers[:], root.level
    yield
    for handler in root.handlers:
        if handler not in handlers:
            handler.close()
    root.handlers[:] = handlers
    root.setLevel(level)


def _settings(tmp_path: Path, **overrides: object) -> LoggingSettings:
    values: dict[str, object] = {"run_id": "run-1", "directory": tmp_path / "logs"}
    values.update(overrides)
    return LoggingSettings(**values)  # type: ignore[arg-type]


def _records(path: Path) -> list[dict[str, object]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def test_records_go_to_a_json_lines_file_named_after_the_run(tmp_path: Path) -> None:
    path = configure_logging(_settings(tmp_path), console_stream=io.StringIO(), now=NOW)
    logging.getLogger("trip_evaluator.test").info("found %d trips", 3)

    assert path == tmp_path / "logs" / "run-1.jsonl"
    [record] = _records(path)
    assert record["level"] == "INFO"
    assert record["logger"] == "trip_evaluator.test"
    assert record["message"] == "found 3 trips"
    assert datetime.fromisoformat(str(record["time"])).tzinfo is not None


def test_each_record_carries_the_current_context(tmp_path: Path) -> None:
    path = configure_logging(_settings(tmp_path), console_stream=io.StringIO(), now=NOW)
    with log_context(run_id="run-1", stage="search", trip="azzorre"):
        logging.getLogger("weroad_catalog.client").debug("GET /travels/azzorre")

    [record] = _records(path)
    assert record["context"] == {"run_id": "run-1", "stage": "search", "trip": "azzorre"}


def test_the_context_follows_asyncio_tasks(tmp_path: Path) -> None:
    path = configure_logging(_settings(tmp_path), console_stream=io.StringIO(), now=NOW)

    async def fetch() -> None:
        await asyncio.sleep(0)
        logging.getLogger("trip_evaluator.test").info("fetched")

    async def scenario() -> None:
        with log_context(stage="flights"):
            await asyncio.create_task(fetch())

    asyncio.run(scenario())
    [record] = [r for r in _records(path) if r["logger"] == "trip_evaluator.test"]
    assert record["context"] == {"stage": "flights"}


def test_an_exception_stays_on_one_line_of_the_file(tmp_path: Path) -> None:
    path = configure_logging(_settings(tmp_path), console_stream=io.StringIO(), now=NOW)
    try:
        raise ValueError("bad\nvalue")
    except ValueError:
        logging.getLogger("trip_evaluator.test").exception("parsing failed")

    lines = path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1
    record = json.loads(lines[0])
    assert "ValueError: bad\nvalue" in str(record["exception"])


def test_the_console_shows_readable_lines_with_the_context(tmp_path: Path) -> None:
    console = io.StringIO()
    configure_logging(_settings(tmp_path), console_stream=console, now=NOW)
    with log_context(stage="search"):
        logging.getLogger("trip_evaluator.test").warning("no meeting time")

    line = console.getvalue().strip()
    assert line.endswith("WARNING  trip_evaluator.test [stage=search]: no meeting time")


def test_default_levels_keep_debug_out_of_the_console_but_in_the_file(tmp_path: Path) -> None:
    console = io.StringIO()
    path = configure_logging(_settings(tmp_path), console_stream=console, now=NOW)
    logging.getLogger("trip_evaluator.test").debug("request details")

    assert console.getvalue() == ""
    assert [r["message"] for r in _records(path)] == ["request details"]


def test_levels_are_configurable(tmp_path: Path) -> None:
    console = io.StringIO()
    settings = _settings(tmp_path, console_level="DEBUG", file_level="WARNING")
    path = configure_logging(settings, console_stream=console, now=NOW)
    logging.getLogger("trip_evaluator.test").info("progress")

    assert "progress" in console.getvalue()
    assert path.read_text(encoding="utf-8") == ""


def test_configuring_twice_does_not_duplicate_output(tmp_path: Path) -> None:
    console = io.StringIO()
    configure_logging(_settings(tmp_path), console_stream=console, now=NOW)
    configure_logging(_settings(tmp_path, run_id="run-2"), console_stream=console, now=NOW)
    logging.getLogger("trip_evaluator.test").info("once")

    assert console.getvalue().count("once") == 1


def test_registered_secrets_are_masked_in_every_output(tmp_path: Path) -> None:
    console = io.StringIO()
    masker = SecretMasker()
    masker.register("sk-live-123456")
    path = configure_logging(_settings(tmp_path), console_stream=console, masker=masker, now=NOW)
    log = logging.getLogger("trip_evaluator.test")
    log.info("key=%s", "sk-live-123456")
    try:
        raise RuntimeError("rejected sk-live-123456")
    except RuntimeError:
        log.exception("provider error")

    assert "sk-live-123456" not in console.getvalue()
    assert "sk-live-123456" not in path.read_text(encoding="utf-8")
    assert "key=***" in console.getvalue()


def test_secrets_registered_after_configuration_are_masked_too(tmp_path: Path) -> None:
    console = io.StringIO()
    masker = SecretMasker()
    configure_logging(_settings(tmp_path), console_stream=console, masker=masker, now=NOW)
    masker.register("token-abcdef")
    logging.getLogger("trip_evaluator.test").warning("using token-abcdef")

    assert "token-abcdef" not in console.getvalue()


def test_a_longer_secret_is_masked_before_a_shorter_one_it_contains() -> None:
    masker = SecretMasker()
    masker.register("abcd")
    masker.register("abcd-efgh")
    assert masker.mask("x abcd-efgh y abcd") == "x *** y ***"


@pytest.mark.parametrize("secret", ["", "abc"])
def test_secrets_too_short_to_mask_safely_are_rejected(secret: str) -> None:
    with pytest.raises(ValueError, match="at least 4 characters"):
        SecretMasker().register(secret)


@pytest.mark.parametrize("run_id", ["", "../evil", "a/b", "run 1"])
def test_a_run_id_that_is_not_a_safe_file_name_is_rejected(tmp_path: Path, run_id: str) -> None:
    with pytest.raises(ValueError, match="run_id"):
        _settings(tmp_path, run_id=run_id)


def test_an_unknown_level_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="unknown log level 'LOUD'"):
        _settings(tmp_path, console_level="LOUD")


def _age(path: Path, days: float) -> None:
    timestamp = (NOW - timedelta(days=days)).timestamp()
    os.utime(path, (timestamp, timestamp))


def test_old_run_logs_are_deleted_and_recent_ones_kept(tmp_path: Path) -> None:
    old, recent, other = tmp_path / "old.jsonl", tmp_path / "recent.jsonl", tmp_path / "x.txt"
    for path in (old, recent, other):
        path.write_text("")
    _age(old, 31)
    _age(recent, 29)
    _age(other, 400)

    deleted = delete_expired_logs(tmp_path, max_age=timedelta(days=30), now=NOW)

    assert deleted == [old]
    assert not old.exists()
    assert recent.exists()
    assert other.exists()


def test_retention_on_a_missing_directory_deletes_nothing(tmp_path: Path) -> None:
    assert delete_expired_logs(tmp_path / "none", max_age=timedelta(days=1), now=NOW) == []


def test_configuration_applies_retention(tmp_path: Path) -> None:
    directory = tmp_path / "logs"
    directory.mkdir()
    stale = directory / "run-0.jsonl"
    stale.write_text("")
    _age(stale, 31)

    configure_logging(_settings(tmp_path), console_stream=io.StringIO(), now=NOW)

    assert not stale.exists()


def test_a_requested_stack_trace_is_kept_in_the_file(tmp_path: Path) -> None:
    path = configure_logging(_settings(tmp_path), console_stream=io.StringIO(), now=NOW)
    logging.getLogger("trip_evaluator.test").info("checkpoint", stack_info=True)

    [record] = _records(path)
    assert "Stack (most recent call last)" in str(record["stack"])


def test_a_log_exactly_as_old_as_the_retention_is_kept(tmp_path: Path) -> None:
    boundary = tmp_path / "boundary.jsonl"
    boundary.write_text("")
    _age(boundary, 30)

    assert delete_expired_logs(tmp_path, max_age=timedelta(days=30), now=NOW) == []
    assert boundary.exists()
