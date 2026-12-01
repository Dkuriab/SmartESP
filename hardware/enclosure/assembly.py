"""Сборка деталей, объём камеры динамика и положения деталей для печати."""

from dataclasses import dataclass

from build123d import Axis, Part

import body
import bottom
import dummies
import front
from params import Params
from shapes import box, cyl_y


@dataclass
class Parts:
    """Печатные детали в координатах сборки (см. params.py)."""

    body: Part
    baffle: Part
    grille: Part
    bottom_plate: Part
    mic_cover: Part

    def items(self) -> list[tuple[str, Part]]:
        return [(k, getattr(self, k)) for k in ("body", "baffle", "grille", "bottom_plate", "mic_cover")]


def build(p: Params) -> Parts:
    """Построить все печатные детали."""
    return Parts(
        body=body.body(p),
        baffle=front.baffle(p),
        grille=front.grille(p),
        bottom_plate=bottom.bottom_plate(p),
        mic_cover=bottom.mic_cover(p),
    )


def chamber_air(p: Params, parts: Parts) -> Part:
    """Воздух закрытой камеры динамика: полость над перегородкой за дефлектором
    минус все детали и вытеснение динамика (цилиндр Ø spk_body_d × spk_depth
    от лицевой стороны рамы, как в брифе). Возвращает самое большое тело."""
    region = box(-p.inner_half, p.inner_half, p.y_baffle, p.y_back_in, p.z_div0, p.z_ceiling)
    region -= parts.body
    region -= parts.baffle
    region -= parts.mic_cover
    y_frame = p.y_baffle - p.spk_frame_t
    region -= cyl_y(0, p.spk_z, p.spk_body_d, y_frame, y_frame + p.spk_depth)
    return max(region.solids(), key=lambda s: s.volume)


def to_print(name: str, part: Part) -> Part:
    """Повернуть деталь так, как её класть на стол, и поставить на z = 0."""
    if name == "body":
        part = part.rotate(Axis.X, -90)  # задней стенкой вниз, проём лица вверх
    elif name in ("baffle", "grille"):
        part = part.rotate(Axis.X, 90)  # лицом вниз
    elif name == "mic_cover":
        part = part.rotate(Axis.Y, 90)  # наружной пластиной вниз
    bb = part.bounding_box()
    c = bb.center()
    return part.translate((-c.X, -c.Y, -bb.min.Z))


def explode(p: Params, parts: Parts) -> list[tuple[str, Part]]:
    """Детали и покупные модели, разнесённые для картинки сборки."""
    d = 0.55 * p.size
    down = (0, 0, -1.0 * d)
    return [
        ("body", parts.body),
        ("mic_cover", parts.mic_cover.translate((0.5 * d, 0, 0.25 * d))),
        ("grille", parts.grille.translate((0, -1.6 * d, 0))),
        ("speaker", dummies.speaker(p).translate((0, -1.05 * d, 0))),
        ("baffle", parts.baffle.translate((0, -0.5 * d, 0))),
        ("bottom_plate", parts.bottom_plate.translate(down)),
        ("devkit", dummies.devkit(p).translate(down)),
        ("amp", dummies.amp(p).translate(down)),
    ]
