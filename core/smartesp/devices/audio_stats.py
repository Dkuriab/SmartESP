"""audio_stats колонки (прошивка 0.9.0): сводка звука за ~1 с, пока динамик играет, и 3 с после.

Диагностика эхоподавления: уровни сырого микрофона, образца (звук динамика) и очищенного звука
AFE, обрезанные отсчёты, наибольшая вероятность слова пробуждения и порог. Ядро ничего с ней не
делает — пишет одну строку INFO в журнал на каждое сообщение. Старая прошивка его не шлёт.
"""

from __future__ import annotations

import logging
import math
from dataclasses import dataclass
from typing import Any

logger = logging.getLogger(__name__)

MAX_COUNT = 0xFFFFFFFF  # счётчики колонки — uint32
_LEVELS = ("mic_rms", "mic_peak", "ref_rms", "clean_rms")  # дБFS, обязательные
_COUNTS = ("mic_clip", "ref_clip", "samples")  # необязательные, нет — 0


@dataclass(frozen=True)
class AudioStats:
    """Сводка звука колонки за окно ~1 с. Уровни — дБFS (−100 — тишина), вероятности — 0..1.

    delay_ms — сдвиг образца эха (None — колонка не сообщила)."""

    playing: bool
    mic_rms: float
    mic_peak: float
    mic_clip: int
    ref_rms: float
    ref_clip: int
    clean_rms: float
    wake_max: float
    wake_raw: float
    cutoff: float
    delay_ms: int | None
    samples: int

    @property
    def suppression_db(self) -> float:
        """Насколько очищенный звук тише микрофона, дБ (оценка подавления эха и шума)."""
        return self.mic_rms - self.clean_rms

    @property
    def wake_margin(self) -> float:
        """Наибольшая вероятность слова минус порог: < 0 — до срабатывания не хватило столько."""
        return self.wake_max - self.cutoff


def _number(value: object) -> float | None:
    """Конечное число (не bool) или None."""
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    try:
        number = float(value)
    except OverflowError:
        return None
    return number if math.isfinite(number) else None


def _count(value: object) -> int | None:
    """Целое 0..uint32 (не bool) или None."""
    if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= MAX_COUNT:
        return None
    return value


def _probability(value: object) -> float | None:
    number = _number(value)
    return number if number is not None and 0.0 <= number <= 1.0 else None


def parse_audio_stats(data: dict[str, Any]) -> AudioStats | None:
    """audio_stats из JSON; нет обязательного поля или оно неверно — None."""
    playing = data.get("playing")
    levels = [_number(data.get(key)) for key in _LEVELS]
    counts = [_count(data.get(key, 0)) for key in _COUNTS]
    wake_max, wake_raw, cutoff = (
        _probability(data.get(key, default))
        for key, default in (("wake_max", None), ("wake_raw", 0.0), ("cutoff", None))
    )
    if not isinstance(playing, bool) or wake_max is None or wake_raw is None or cutoff is None:
        return None
    if None in levels or None in counts:
        return None
    mic_rms, mic_peak, ref_rms, clean_rms = (v for v in levels if v is not None)
    mic_clip, ref_clip, samples = (v for v in counts if v is not None)
    delay = _count(data.get("delay_ms"))
    return AudioStats(
        playing,
        mic_rms,
        mic_peak,
        mic_clip,
        ref_rms,
        ref_clip,
        clean_rms,
        wake_max,
        wake_raw,
        cutoff,
        delay,
        samples,
    )


def describe_audio_stats(device_id: str, stats: AudioStats) -> str:
    """Строка журнала: все числа сводки, подавление эха и запас вероятности слова до порога."""
    delay = "?" if stats.delay_ms is None else str(stats.delay_ms)
    return (
        f"audio_stats {device_id}: {'playing' if stats.playing else 'tail'}"
        f" | mic {stats.mic_rms:.1f} dBFS peak {stats.mic_peak:.1f} clip {stats.mic_clip}"
        f" | ref {stats.ref_rms:.1f} dBFS clip {stats.ref_clip}"
        f" | clean {stats.clean_rms:.1f} dBFS"
        f" | suppression {stats.suppression_db:.1f} dB"
        f" | wake max {stats.wake_max:.3f} raw {stats.wake_raw:.3f}"
        f" cutoff {stats.cutoff:.3f} margin {stats.wake_margin:+.3f}"
        f" | delay {delay} ms | {stats.samples} samples"
    )


def log_audio_stats(device_id: str, stats: AudioStats) -> None:
    """Одна строка INFO в журнал ядра на сообщение колонки."""
    logger.info("%s", describe_audio_stats(device_id, stats))
