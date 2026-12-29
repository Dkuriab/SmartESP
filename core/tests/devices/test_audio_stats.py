"""audio_stats колонки (прошивка 0.9.0): разбор, строка журнала, запись в журнал хабом."""

import asyncio
import json
import logging
from typing import Any

import pytest
from hub_helpers import FakeClock, connect, eventually, make_hub

from smartesp.devices import parse_message
from smartesp.devices.audio_stats import AudioStats, describe_audio_stats

LOGGER = "smartesp.devices.audio_stats"

FIELDS: dict[str, Any] = {
    "playing": True,
    "samples": 16000,
    "mic_rms": -31.2,
    "mic_peak": -4.1,
    "mic_clip": 12,
    "ref_rms": -18.0,
    "ref_clip": 0,
    "clean_rms": -45.3,
    "wake_max": 0.031,
    "wake_raw": 0.12,
    "cutoff": 0.9,
    "delay_ms": 20,
}


def frame(**changes: Any) -> str:
    fields = {**FIELDS, **changes}
    return json.dumps({"type": "audio_stats", **{k: v for k, v in fields.items() if v is not ...}})


def test_parse_full() -> None:
    assert parse_message(frame()) == AudioStats(
        playing=True,
        mic_rms=-31.2,
        mic_peak=-4.1,
        mic_clip=12,
        ref_rms=-18.0,
        ref_clip=0,
        clean_rms=-45.3,
        wake_max=0.031,
        wake_raw=0.12,
        cutoff=0.9,
        delay_ms=20,
        samples=16000,
    )


def test_parse_optional_fields_missing() -> None:
    stats = parse_message(frame(samples=..., mic_clip=..., ref_clip=..., wake_raw=..., delay_ms=...))
    assert isinstance(stats, AudioStats)
    assert (stats.samples, stats.mic_clip, stats.ref_clip, stats.wake_raw, stats.delay_ms) == (
        0,
        0,
        0,
        0.0,
        None,
    )


@pytest.mark.parametrize(
    "changes",
    [
        {"playing": ...},
        {"playing": 1},
        {"mic_rms": ...},
        {"clean_rms": "x"},
        {"ref_rms": True},
        {"mic_peak": float("nan")},
        {"wake_max": ...},
        {"wake_max": 1.5},
        {"cutoff": -0.1},
        {"mic_clip": -1},
        {"samples": 2**32},
        {"ref_clip": 1.5},
    ],
)
def test_parse_rejects_bad(changes: dict[str, Any]) -> None:
    assert parse_message(frame(**changes)) is None


def test_bad_delay_is_unknown_not_rejected() -> None:
    stats = parse_message(frame(delay_ms="20"))
    assert isinstance(stats, AudioStats) and stats.delay_ms is None


def test_describe_shows_numbers_suppression_and_margin() -> None:
    stats = parse_message(frame())
    assert isinstance(stats, AudioStats)
    line = describe_audio_stats("A", stats)
    assert line == (
        "audio_stats A: playing | mic -31.2 dBFS peak -4.1 clip 12 | ref -18.0 dBFS clip 0"
        " | clean -45.3 dBFS | suppression 14.1 dB | wake max 0.031 raw 0.120 cutoff 0.900"
        " margin -0.869 | delay 20 ms | 16000 samples"
    )


def test_describe_tail_and_unknown_delay() -> None:
    stats = parse_message(frame(playing=False, delay_ms=..., wake_max=0.95))
    assert isinstance(stats, AudioStats)
    line = describe_audio_stats("B", stats)
    assert line.startswith("audio_stats B: tail |")
    assert "margin +0.050" in line and "delay ? ms" in line


async def test_hub_logs_one_info_line_per_message(caplog: pytest.LogCaptureFixture) -> None:
    hub = make_hub(FakeClock())
    conn, task = await connect(hub, "A", protocol=5)
    with caplog.at_level(logging.INFO, logger=LOGGER):
        conn.feed(frame())
        conn.feed(frame(playing=False, clean_rms=-60.0))
        await eventually(lambda: len([r for r in caplog.records if r.name == LOGGER]) == 2)
    records = [r for r in caplog.records if r.name == LOGGER]
    assert [r.levelno for r in records] == [logging.INFO, logging.INFO]
    assert "audio_stats A: playing" in records[0].getMessage()
    assert "clean -60.0 dBFS | suppression 28.8 dB" in records[1].getMessage()
    assert conn.sent_json() == []  # ядро колонке ничего не отвечает
    task.cancel()


async def test_hub_quiet_on_garbage_and_old_firmware(caplog: pytest.LogCaptureFixture) -> None:
    hub = make_hub(FakeClock())
    conn, task = await connect(hub, "A", protocol=5)
    with caplog.at_level(logging.DEBUG):
        conn.feed(frame(mic_rms="loud"))  # неверное — пропускается молча
        conn.feed_json("played", turn=1, bytes=0)  # обычный трафик старой прошивки
        await asyncio.sleep(0.05)
    assert not [r for r in caplog.records if r.name == LOGGER or r.levelno >= logging.WARNING]
    task.cancel()
