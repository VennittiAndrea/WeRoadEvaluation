import asyncio

import pytest

from trip_evaluator.application.log_context import current_log_context, log_context


def test_the_context_is_empty_by_default() -> None:
    assert dict(current_log_context()) == {}


def test_fields_are_visible_inside_the_block_and_gone_after_it() -> None:
    with log_context(run_id="r1", stage="search"):
        assert dict(current_log_context()) == {"run_id": "r1", "stage": "search"}
    assert dict(current_log_context()) == {}


def test_nested_blocks_merge_and_the_inner_value_wins() -> None:
    with log_context(run_id="r1", stage="search"):
        with log_context(stage="flights", origin="BLQ"):
            assert dict(current_log_context()) == {
                "run_id": "r1",
                "stage": "flights",
                "origin": "BLQ",
            }
        assert dict(current_log_context()) == {"run_id": "r1", "stage": "search"}


def test_the_context_is_restored_when_the_block_raises() -> None:
    with pytest.raises(RuntimeError), log_context(stage="search"):
        raise RuntimeError
    assert dict(current_log_context()) == {}


def test_the_context_cannot_be_modified_through_the_returned_mapping() -> None:
    with log_context(stage="search"):
        context = current_log_context()
        with pytest.raises(TypeError):
            context["stage"] = "other"  # type: ignore[index]


def test_a_task_started_inside_a_block_inherits_its_context() -> None:
    async def scenario() -> dict[str, str]:
        with log_context(run_id="r1"):
            return await asyncio.create_task(_context_seen_by_task())

    assert asyncio.run(scenario()) == {"run_id": "r1"}


def test_concurrent_tasks_keep_separate_contexts() -> None:
    async def worker(origin: str) -> dict[str, str]:
        with log_context(origin=origin):
            await asyncio.sleep(0)
            return dict(current_log_context())

    async def scenario() -> list[dict[str, str]]:
        with log_context(run_id="r1"):
            return list(await asyncio.gather(worker("BLQ"), worker("MXP")))

    assert asyncio.run(scenario()) == [
        {"run_id": "r1", "origin": "BLQ"},
        {"run_id": "r1", "origin": "MXP"},
    ]


async def _context_seen_by_task() -> dict[str, str]:
    await asyncio.sleep(0)
    return dict(current_log_context())
