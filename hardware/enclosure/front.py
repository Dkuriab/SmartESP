"""Лицо колонки: дефлектор с динамиком и съёмная решётка.

Дефлектор печатается лицом на стол, решётка — тоже лицом на стол."""

import math

from build123d import Circle, Cone, Part, Plane, Pos, Sketch, chamfer, extrude

from params import Params
from shapes import box, cyl_y, rrect_y, single


def _outline(p: Params, inset: float, y0: float, y1: float) -> Part:
    """Контур лицевого проёма, уменьшенный на inset, вытянутый по Y."""
    w = 2 * (p.open_half_w - inset)
    h = p.open_z1 - p.open_z0 - 2 * inset
    return rrect_y(0, (p.open_z0 + p.open_z1) / 2, w, h, p.front_opening_r - inset, y0, y1)


def _skirt_ring(p: Params, grow: float, y0: float, y1: float) -> Part:
    """Кольцо по контуру юбки решётки; grow расширяет его в обе стороны (паз)."""
    outer = p.fit + p.skirt_inset - grow
    inner = p.fit + p.skirt_inset + p.skirt_t + grow
    return _outline(p, outer, y0, y1) - _outline(p, inner, y0 - 1, y1 + 1)


def _spk_holes(p: Params) -> list[tuple[float, float]]:
    a = p.spk_slot_pitch / 2
    return [(sx * a, p.spk_z + sz * a) for sx in (-1, 1) for sz in (-1, 1)]


def baffle(p: Params) -> Part:
    """Дефлектор: вырез под динамик, канавка уплотнителя, 4 бобышки под M4,
    4 потайных отверстия M3 в корпус, паз под губу решётки."""
    y0, y1 = p.y_baffle, p.y_seat
    b = _outline(p, p.fit, y0, y1)
    b -= cyl_y(0, p.spk_z, p.spk_cutout_d, y0 - 1, y1 + 1)
    gasket_in = p.spk_cutout_d + 2
    b -= cyl_y(0, p.spk_z, gasket_in + 2 * p.gasket_w, y0 - 1, y0 + p.gasket_depth) - cyl_y(
        0, p.spk_z, gasket_in, y0 - 2, y0 + 2)
    b -= _skirt_ring(p, p.fit, y0 - 1, y0 + p.lip_depth)
    hole = p.m4_tap_d if p.spk_screw == "self_tap" else p.m4_insert_d
    for x, z in _spk_holes(p):
        b += cyl_y(x, z, p.spk_boss_d, y1 - 0.5, y1 + p.spk_boss_len)
        b -= cyl_y(x, z, hole, y0 - 1, y1 + p.spk_boss_len + 1)
    for x, z in p.baffle_screws:
        b -= cyl_y(x, z, p.m3_clear_d, y0 - 1, y1 + 1)
        csk = p.m3_csk_d / 2 - p.m3_clear_d / 2  # глубина потая 90°
        cone = Cone(p.m3_csk_d / 2 + 0.5, p.m3_clear_d / 2, csk + 0.5)
        b -= Plane(origin=(x, y0 - 0.5, z), x_dir=(1, 0, 0), z_dir=(0, 1, 0)) * cone.translate(
            (0, 0, (csk + 0.5) / 2))
    return single(b)


def _perforation(p: Params) -> tuple[list[tuple[float, float]], float]:
    """Центры отверстий (x, z от центра проёма) на шестиугольной сетке внутри
    поля со скруглёнными углами и z центра проёма."""
    hw = p.open_half_w - p.fit - p.grille_border
    zc = (p.open_z0 + p.open_z1) / 2
    hh = (p.open_z1 - p.open_z0) / 2 - p.fit - p.grille_border
    pitch, r = p.hole_pitch, p.hole_d / 2
    row_h = pitch * math.sqrt(3) / 2
    pts = []
    for j in range(-int(hh / row_h) - 1, int(hh / row_h) + 2):
        shift = pitch / 2 if j % 2 else 0.0
        for i in range(-int(hw / pitch) - 1, int(hw / pitch) + 2):
            x, z = i * pitch + shift, j * row_h
            if _inside_rrect(x, z, hw - r, hh - r, p.perf_corner_r - r):
                pts.append((x, z))
    return pts, zc


def _inside_rrect(x: float, z: float, hw: float, hh: float, r: float) -> bool:
    ax, az = abs(x), abs(z)
    if ax > hw or az > hh:
        return False
    cx, cz = hw - r, hh - r
    if ax > cx and az > cz:
        return (ax - cx) ** 2 + (az - cz) ** 2 <= r * r
    return True


def _frame_reliefs(p: Params) -> list[Part]:
    """Вырезы в верхнем и нижнем участке юбки там, куда заходит рама динамика
    (у рамы срезаны углы, поэтому вырез — только по середине края)."""
    a = p.spk_frame / 2
    half = p.spk_frame_diag / 2 * math.sqrt(2) - a + 2.0  # полуширина прямого края рамы + запас
    inner = p.fit + p.skirt_inset + p.skirt_t + 0.3
    y0, reliefs = p.grille_t, []
    if p.spk_z + a > p.open_z1 - inner:
        reliefs.append(box(-half, half, y0, p.y_seat, p.spk_z + a - 3, p.open_z1 + 1))
    if p.spk_z - a < p.open_z0 + inner:
        reliefs.append(box(-half, half, y0, p.y_seat, p.open_z0 - 1, p.spk_z - a + 3))
    return reliefs


def grille(p: Params) -> Part:
    """Решётка: лицевая пластина с перфорацией, юбка с губой в паз дефлектора,
    4 бобышки с гнёздами под магниты Ø6×3 (липнут к стальным винтам дефлектора)."""
    t = p.grille_t
    plate = _outline(p, p.fit, 0, t)
    plate = chamfer(plate.edges().filter_by(lambda e: abs(e.center().Y) < 1e-6), p.grille_chamfer)
    pts, zc = _perforation(p)
    pl = Plane(origin=(0, -1, zc), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
    dots = Sketch() + [Pos(x, -z) * Circle(p.hole_d / 2) for x, z in pts]
    plate -= extrude(pl * dots, amount=t + 2)
    g = plate + _skirt_ring(p, 0, t - 0.5, p.y_baffle + p.lip_depth - p.fit)
    for relief in _frame_reliefs(p):
        g -= relief
    for x, z in p.baffle_screws:
        g += cyl_y(x, z, p.magnet_boss_d, t - 0.5, p.y_baffle - p.fit)
        g -= cyl_y(x, z, p.magnet_d + 0.2, p.y_baffle - p.fit - p.magnet_h - 0.2, p.y_baffle)
    return single(g)
