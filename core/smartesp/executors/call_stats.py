"""Замер одного обращения к модели: когда ответил сервер, сколько модель думала и когда пошёл текст.

Строка итога пишется в журнал после каждого обращения — по ней видно, где теряется время хода:
загрузка модели (долгий ответ сервера), размышления (много символов до текста) или длинный
запрос (много инструментов).
"""

import json
import time
from collections.abc import Callable
from typing import Any, cast


def _ms(value: float | None) -> str:
    return "—" if value is None else f"{value:.0f} мс"


def _kb(size: int) -> str:
    return f"{size / 1024:.1f} КБ"


def _size(value: object) -> int:
    return len(json.dumps(value, ensure_ascii=False).encode())


class CallStats:
    """Счётчики одного потока chat/completions; время — от создания (отправки запроса)."""

    def __init__(
        self,
        service: str,
        model: str,
        reasoning: str,
        body: dict[str, Any],
        *,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        """body — тело запроса (для размеров); reasoning — уровень рассуждения исполнителя."""
        self._title = f"{service} «{model}»"
        self._reasoning_off = reasoning == "off"
        self._clock = clock
        self._start = clock()
        self._messages = len(cast(list[object], body.get("messages") or []))
        tools = cast(list[object], body.get("tools") or [])
        self._tools, self._tools_size, self._body_size = len(tools), _size(tools), _size(body)
        self._responded: float | None = None
        self._first_token: float | None = None
        self._first_text: float | None = None
        self._thought = 0
        self._raw_content = 0
        self._text = 0
        self._usage: tuple[int, int] | None = None

    def _elapsed(self) -> float:
        return (self._clock() - self._start) * 1000

    def responded(self) -> None:
        """Сервер прислал заголовки ответа (до них — очередь и загрузка модели)."""
        self._responded = self._elapsed()

    def delta(self, delta: dict[str, Any]) -> None:
        """Кусок потока: рассуждение (reasoning_content / reasoning) и сырой текст."""
        thought = str(delta.get("reasoning_content") or delta.get("reasoning") or "")
        content = str(delta.get("content") or "")
        if (thought or content or delta.get("tool_calls")) and self._first_token is None:
            self._first_token = self._elapsed()
        self._thought += len(thought)
        self._raw_content += len(content)

    def shown(self, text: str) -> None:
        """Текст, отданный в ответ (после вырезания <think>…</think>)."""
        if text and self._first_text is None:
            self._first_text = self._elapsed()
        self._text += len(text)

    def usage(self, data: dict[str, Any]) -> None:
        """Счётчики токенов из куска потока, если сервис их прислал."""
        usage = data.get("usage")
        if isinstance(usage, dict):
            counts = cast(dict[str, Any], usage)
            self._usage = (int(counts.get("prompt_tokens") or 0), int(counts.get("completion_tokens") or 0))

    @property
    def reasoning_chars(self) -> int:
        """Символы размышлений: поля рассуждения и текст, вырезанный фильтром (<think>…</think>)."""
        return self._thought + max(0, self._raw_content - self._text)

    def thought_while_off(self) -> bool:
        """Модель думала, хотя рассуждение у исполнителя выключено (время до ответа уходит на это)."""
        return self._reasoning_off and self.reasoning_chars > 0

    def summary(self, failed: bool = False) -> str:
        """Строка для журнала."""
        parts = [
            f"{self._title}{': сбой' if failed else ''}: запрос {_kb(self._body_size)} "
            f"(сообщений {self._messages}, инструментов {self._tools} — {_kb(self._tools_size)})",
            f"сервер ответил через {_ms(self._responded)}",
            f"первый токен {_ms(self._first_token)}",
            f"размышления {self.reasoning_chars} симв.",
            f"первый текст {_ms(self._first_text)}",
            f"текста {self._text} симв.",
        ]
        if self._usage is not None:
            parts.append(f"токены: запрос {self._usage[0]}, ответ {self._usage[1]}")
        parts.append(f"всего {_ms(self._elapsed())}")
        return "; ".join(parts)
