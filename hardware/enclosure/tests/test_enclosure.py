"""Проверки геометрии корпуса: детали строятся, размеры и посадки сходятся."""

import itertools
import math

import pytest
from build123d import CenterOf, GeomType, Part

import dummies
from assembly import Parts, build, chamber_air, to_print
from params import Params
from shapes import box, rrect_y

P = Params()
BED = 180.0  # стол Bambu A1 mini и больше


@pytest.fixture(scope="module")
def parts() -> Parts:
    return build(P)


def _overlap(a: Part, b: Part) -> float:
    common = a & b
    return sum(s.volume for s in common.solids()) if common is not None else 0.0


def test_parts_are_single_valid_solids(parts: Parts) -> None:
    for name, part in parts.items():
        assert part.is_valid, name
        assert len(part.solids()) == 1, name
        assert part.volume > 100, name


def test_outer_size(parts: Parts) -> None:
    bb = parts.body.bounding_box()
    for lo, hi in ((bb.min.X, bb.max.X), (bb.min.Y, bb.max.Y), (bb.min.Z, bb.max.Z)):
        assert hi - lo == pytest.approx(P.size, abs=0.01)
    for name, part in parts.items():  # решётка и дно — заподлицо, ничего не выступает
        pb = part.bounding_box()
        assert pb.min.Y >= -0.01 and pb.min.Z >= -0.01 and pb.max.Y <= P.size + 0.01, name


def test_chamber_volume(parts: Parts) -> None:
    litres = chamber_air(P, parts).volume / 1e6
    assert 0.9 <= litres <= 1.2


def test_every_part_fits_bed(parts: Parts) -> None:
    for name, part in parts.items():
        size = to_print(name, part).bounding_box().size
        assert max(size.X, size.Y, size.Z) <= BED, name


def _port_probe(x: float, grow: float = 0.0) -> Part:
    """Сечение гнезда USB-C (овал), протянутое сквозь заднюю стенку."""
    w, h = P.usb_port_w + 2 * grow, P.usb_port_h + 2 * grow
    return rrect_y(x, P.usb_port_z, w, h, h / 2 - 0.01, P.y_back_in - 0.5, P.size + 1)


def test_usb_cutout_lines_up_with_devkit_port(parts: Parts) -> None:
    cx, _ = P.devkit_center
    usb_x = cx + P.usb_offset
    assert usb_x == pytest.approx(P.usb_x)
    # порт «USB» модели платы стоит ровно в вырезе: гнездо проходит насквозь
    port = dummies.devkit_ports(P)["usb"].bounding_box().center()
    assert (port.X, port.Z) == pytest.approx((P.usb_x, P.usb_port_z), abs=0.01)
    assert _overlap(parts.body, _port_probe(usb_x)) < 1e-6
    # вырез не шире нужного: сдвиг на 1 мм уже упирается в стенку
    assert _overlap(parts.body, _port_probe(usb_x + 1.0)) > 0
    assert _overlap(parts.body, _port_probe(usb_x, grow=0.6)) > 0
    # второй порт (UART) остаётся внутри
    assert _overlap(parts.body, _port_probe(cx + P.uart_offset)) > 0


def test_speaker_screw_pattern_71(parts: Parts) -> None:
    hole = P.m4_tap_d if P.spk_screw == "self_tap" else P.m4_insert_d
    centers = set()
    for f in parts.baffle.faces().filter_by(GeomType.CYLINDER):
        c = f.center(CenterOf.BOUNDING_BOX)
        near_speaker = math.hypot(c.X, c.Z - P.spk_z) < P.spk_frame_diag / 2  # не винты M3 по углам
        if abs(f.radius - hole / 2) < 1e-3 and near_speaker:
            centers.add((round(c.X, 3), round(c.Z, 3)))
    assert len(centers) == 4
    dists = sorted(math.dist(a, b) for a, b in itertools.combinations(centers, 2))
    assert dists[:4] == pytest.approx([P.spk_slot_pitch] * 4, abs=0.01)
    assert dists[4:] == pytest.approx([P.spk_slot_pitch * math.sqrt(2)] * 2, abs=0.01)
    xs = sorted({x for x, _ in centers})
    assert sum(xs) == pytest.approx(0, abs=0.01)  # динамик по центру


def test_parts_do_not_collide(parts: Parts) -> None:
    items = list(parts.items()) + [
        ("speaker", dummies.speaker(P)),
        ("devkit", dummies.devkit(P)),
        ("amp", dummies.amp(P)),
        ("mic", dummies.mic(P)),
    ]
    for (na, a), (nb, b) in itertools.combinations(items, 2):
        assert _overlap(a, b) < 0.5, f"{na} пересекается с {nb}"


def test_sd_keepout_is_clear(parts: Parts) -> None:
    """Под гнездом microSD ничего нет, гнездо — под платой, полочки стоек не глубже 2,5 мм."""
    keep = box(*P.sd_keepout)
    assert _overlap(parts.bottom_plate, keep) < 1e-6
    assert _overlap(parts.body, keep) < 1e-6
    cx, cy = P.devkit_center
    x0, x1, y0, y1, _, _ = P.sd_keepout
    m = P.sd_margin
    assert cx - P.devkit_w / 2 <= x0 + m and x1 - m <= cx + P.devkit_w / 2
    assert P.devkit_pcb_y0 <= y0 + m and y1 - m <= cy + P.devkit_l / 2
    assert P.post_ledge <= 2.5
    # полочки: под платой стойки занимают только полосы шириной post_ledge у краёв
    zb = P.bottom_t + P.devkit_standoff
    inner = box(cx - P.devkit_w / 2 + P.post_ledge + 0.01, cx + P.devkit_w / 2 - P.post_ledge - 0.01,
                P.devkit_pcb_y0 + P.post_ledge + 0.01, cy + P.devkit_l / 2 - P.post_ledge - 0.01,
                P.bottom_t + 0.5, zb)
    assert _overlap(parts.bottom_plate, inner) < 1e-6


def test_devkit_pcb_supported_and_antenna_clear(parts: Parts) -> None:
    """Передние полочки — под самой платой (а не под антенной), выступ антенны свободен."""
    assert P.devkit_pcb_l == pytest.approx(P.devkit_l - P.devkit_antenna_overhang)
    cx, cy = P.devkit_center
    zb = P.bottom_t + P.devkit_standoff
    y0 = P.devkit_pcb_y0
    for sx in (-1, 1):
        edge = cx + sx * P.devkit_w / 2
        xs = sorted((edge, edge - sx * P.post_ledge))
        under_pcb = box(xs[0], xs[1], y0, y0 + P.post_ledge, zb - 0.5, zb)
        assert _overlap(parts.bottom_plate, under_pcb) > 0.5
    mw = P.module_w / 2 + 0.5
    antenna = box(cx - mw, cx + mw, cy - P.devkit_l / 2 - 0.5, y0, zb, zb + P.pcb_t + 5)
    assert _overlap(parts.bottom_plate, antenna) < 1e-6
    assert _overlap(parts.body, antenna) < 1e-6


def test_mic_hole_over_mic(parts: Parts) -> None:
    mx, my = P.mic_center
    probe = box(mx - 0.5, mx + 0.5, my - 0.5, my + 0.5, P.z_ceiling - 2, P.size + 1)
    assert _overlap(parts.body, probe) < 1e-6
    bb = dummies.mic(P).bounding_box()
    assert bb.center().X == pytest.approx(mx) and bb.center().Y == pytest.approx(my)


def test_variants_build() -> None:
    """Варианты: вставки M4 под динамик; размер 118 честно отказывается строиться."""
    import dataclasses

    import front

    insert = front.baffle(dataclasses.replace(P, spk_screw="insert"))
    assert insert.is_valid and len(insert.solids()) == 1
    radii = {round(f.radius, 2) for f in insert.faces().filter_by(GeomType.CYLINDER)}
    assert round(P.m4_insert_d / 2, 2) in radii
    with pytest.raises(ValueError, match="динамик не помещается"):
        _ = dataclasses.replace(P, size=118.0).spk_z
