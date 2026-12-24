"""Замер одного обращения к модели: время до ответа сервера, размышлений и текста, размеры запроса."""

import json
import logging
from collections.abc import Callable

import httpx
import pytest

from smartesp.contracts import ChatMessage, ToolSpec
from smartesp.executors import LmStudioExecutor
from smartesp.executors.call_stats import CallStats

TOOL = ToolSpec("notes_list", "Список заметок", {"type": "object", "properties": {}})


class _Clock:
    def __init__(self) -> None:
        self.now = 100.0

    def __call__(self) -> float:
        return self.now

    def tick(self, ms: float) -> None:
        self.now += ms / 1000


def _stats(clock: _Clock, reasoning: str = "off") -> CallStats:
    body: dict[str, object] = {
        "messages": [{"role": "system", "content": "Ты Кузя."}, {"role": "user", "content": "Привет"}],
        "tools": [{"type": "function", "function": {"name": "a" * 2000}}],
    }
    return CallStats("LM Studio", "qwen3.6", reasoning, body, clock=clock)


def test_summary_has_server_reasoning_text_and_sizes() -> None:
    clock = _Clock()
    stats = _stats(clock)
    clock.tick(120)
    stats.responded()
    clock.tick(380)
    stats.delta({"reasoning_content": "Думаю" * 10})
    clock.tick(1500)
    stats.delta({"content": "Привет!"})
    stats.shown("Привет!")
    stats.usage({"usage": {"prompt_tokens": 900, "completion_tokens": 60}})
    clock.tick(200)
    line = stats.summary()
    assert "LM Studio «qwen3.6»" in line
    assert "сообщений 2, инструментов 1" in line
    assert "сервер ответил через 120 мс" in line
    assert "первый токен 500 мс" in line
    assert "размышления 50 симв." in line
    assert "первый текст 2000 мс" in line
    assert "текста 7 симв." in line
    assert "токены: запрос 900, ответ 60" in line
    assert "всего 2200 мс" in line


def test_hidden_think_tags_count_as_reasoning() -> None:
    clock = _Clock()
    stats = _stats(clock)
    stats.responded()
    stats.delta({"content": "<think>долго думаю</think>Да."})
    stats.shown("Да.")
    assert stats.reasoning_chars == len("<think>долго думаю</think>")
    assert stats.thought_while_off()


def test_no_reasoning_no_warning_and_missing_parts_marked() -> None:
    clock = _Clock()
    stats = _stats(clock, reasoning="high")
    stats.responded()
    stats.delta({"reasoning": "хм"})
    assert not stats.thought_while_off()
    line = stats.summary()
    assert "первый текст —" in line and "токены" not in line


def _executor(handler: Callable[[httpx.Request], httpx.Response]) -> LmStudioExecutor:
    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    return LmStudioExecutor("qwen3.6", "Ты Кузя.", "http://localhost:1234", client=client)


def _sse(*deltas: dict[str, object]) -> bytes:
    chunks = [{"choices": [{"index": 0, "delta": d}]} for d in deltas]
    lines = [f"data: {json.dumps(c, ensure_ascii=False)}\n" for c in chunks]
    return "\n".join([*lines, "data: [DONE]", ""]).encode()


async def test_executor_logs_call_and_warns_when_model_thinks_with_reasoning_off(
    caplog: pytest.LogCaptureFixture,
) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        content = _sse({"reasoning_content": "Сначала подумаю."}, {"content": "Да."})
        return httpx.Response(200, content=content)

    caplog.set_level(logging.INFO, logger="smartesp.executors")
    parts = [p async for p in _executor(handler).run([ChatMessage("user", "Ок?")], (TOOL,))]
    assert [p.text for p in parts] == ["Да."]
    infos = [r.getMessage() for r in caplog.records if r.levelno == logging.INFO]
    assert any("LM Studio «qwen3.6»" in m and "размышления 16 симв." in m for m in infos)
    warnings = [r.getMessage() for r in caplog.records if r.levelno == logging.WARNING]
    assert any("думает, хотя рассуждение выключено" in m for m in warnings)


async def test_executor_logs_failed_call(caplog: pytest.LogCaptureFixture) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, content=b'{"error": "boom"}')

    caplog.set_level(logging.INFO, logger="smartesp.executors")
    with pytest.raises(Exception):  # noqa: B017, PT011 — текст ошибки проверяют другие тесты
        _ = [p async for p in _executor(handler).run([ChatMessage("user", "Ок?")])]
    assert any("сбой" in r.getMessage() and "qwen3.6" in r.getMessage() for r in caplog.records)
