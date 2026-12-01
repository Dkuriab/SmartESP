"""Корпус колонки SmartESP («Кузя»): строит все детали, пишет STL (в положении
для печати), STEP (в координатах сборки) и картинки-превью в out/.

Запуск: uv run python enclosure.py [--no-previews]
"""

import sys
import time
from pathlib import Path

from build123d import export_step, export_stl

import dummies
from assembly import Parts, build, chamber_air, explode, to_print
from params import Params
from render import mesh, render, section_png

OUT = Path(__file__).parent / "out"

COLORS = {
    "body": (0.86, 0.86, 0.84),
    "baffle": (0.30, 0.32, 0.36),
    "grille": (0.20, 0.21, 0.23),
    "bottom_plate": (0.55, 0.57, 0.60),
    "mic_cover": (0.85, 0.45, 0.25),
    "speaker": (0.75, 0.62, 0.30),
    "devkit": (0.15, 0.45, 0.30),
    "amp": (0.55, 0.15, 0.35),
    "mic": (0.25, 0.35, 0.75),
}

LABELS = {
    "body": "корпус",
    "baffle": "дефлектор",
    "grille": "решётка",
    "bottom_plate": "крышка дна",
    "mic_cover": "крышка микрофона",
    "speaker": "динамик",
    "devkit": "DevKit",
    "amp": "MAX98357A",
    "mic": "INMP441",
}


def export(parts: Parts) -> None:
    """STL каждой детали в положении печати и STEP в координатах сборки."""
    OUT.mkdir(exist_ok=True)
    for name, part in parts.items():
        export_stl(to_print(name, part), str(OUT / f"{name}.stl"), tolerance=0.02, angular_tolerance=0.15)
        export_step(part, str(OUT / f"{name}.step"))


def _scene(items: list[tuple[str, object]]) -> list:
    return [mesh(part, COLORS[name]) for name, part in items]


def previews(p: Params, parts: Parts) -> list[Path]:
    """Картинки: спереди, сзади, разнесённая сборка, разрез, детали на столе."""
    inner = [("speaker", dummies.speaker(p)), ("devkit", dummies.devkit(p)), ("amp", dummies.amp(p)),
             ("mic", dummies.mic(p))]
    assembled = list(parts.items())
    paths = [OUT / n for n in ("front.png", "rear.png", "exploded.png", "section.png", "print_layout.png")]
    render(_scene(assembled), (1.0, -1.6, 0.9), str(paths[0]), "Собранная колонка, спереди")
    render(_scene(assembled + inner[1:2]), (-0.9, 1.6, 0.45), str(paths[1]),
           "Сзади: выход USB-C (видно гнездо «USB» платы)")
    render(_scene(explode(p, parts)), (1.3, -1.5, 0.8), str(paths[2]), "Разнесённая сборка")
    cut = [(LABELS[n], part, COLORS[n]) for n, part in assembled + inner]
    section_png(cut, 3.0, str(paths[3]), "Разрез x = 3 мм: камера, отсек, карман микрофона")
    render(_scene(_print_layout(parts)), (0.6, -1.0, 1.1), str(paths[4]), "Детали так, как кладутся на стол")
    return paths


def _print_layout(parts: Parts) -> list[tuple[str, object]]:
    """Детали в положении печати, расставленные в ряд (каждая — на свой стол)."""
    laid, x = [], 0.0
    for name, part in parts.items():
        part = to_print(name, part)
        bb = part.bounding_box()
        laid.append((name, part.translate((x - bb.min.X, 0, 0))))
        x += bb.size.X + 15
    return laid


def report(p: Params, parts: Parts) -> None:
    """Напечатать главные числа: объём камеры, габариты деталей."""
    air = chamber_air(p, parts)
    print(f"Объём воздуха в камере: {air.volume / 1e6:.3f} л")
    print(f"Центр динамика z = {p.spk_z:.1f} мм, порт USB z = {p.usb_port_z:.1f} мм")
    for name, part in parts.items():
        bb = to_print(name, part).bounding_box()
        print(f"{name:13s} {bb.size.X:6.1f} × {bb.size.Y:6.1f} × {bb.size.Z:6.1f} мм (как на столе)")


def main() -> None:
    t = time.time()
    p = Params()
    parts = build(p)
    report(p, parts)
    export(parts)
    if "--no-previews" not in sys.argv:
        for path in previews(p, parts):
            print("картинка:", path)
    print(f"готово за {time.time() - t:.0f} с, файлы в {OUT}")


if __name__ == "__main__":
    main()
