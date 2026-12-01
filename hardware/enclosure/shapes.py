"""Простые тела в координатах корпуса (см. params.py): коробки, призмы, цилиндры."""

from build123d import (
    Align,
    Box,
    Cylinder,
    Keep,
    Part,
    Plane,
    Polygon,
    RectangleRounded,
    Solid,
    extrude,
    split,
)

_MIN = (Align.MIN, Align.MIN, Align.MIN)


def box(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> Part:
    """Коробка по двум углам."""
    return Box(x1 - x0, y1 - y0, z1 - z0, align=_MIN).translate((x0, y0, z0))


def _plane_y(cx: float, y0: float, cz: float) -> Plane:
    """Плоскость XZ в точке (cx, y0, cz), нормаль +Y."""
    return Plane(origin=(cx, y0, cz), x_dir=(1, 0, 0), z_dir=(0, 1, 0))


def rrect_y(cx: float, cz: float, w: float, h: float, r: float, y0: float, y1: float) -> Part:
    """Скруглённый прямоугольник w×h в плоскости XZ, вытянутый по Y от y0 до y1."""
    r = min(r, w / 2 - 0.01, h / 2 - 0.01)
    face = RectangleRounded(w, h, max(r, 0.01))
    return extrude(_plane_y(cx, y0, cz) * face, amount=y1 - y0)


def rrect_z(cx: float, cy: float, w: float, length: float, r: float, z0: float, z1: float) -> Part:
    """Скруглённый прямоугольник w (X) × length (Y), вытянутый по Z."""
    r = min(max(r, 0.01), w / 2 - 0.01, length / 2 - 0.01)
    face = RectangleRounded(w, length, r)
    return extrude(Plane(origin=(cx, cy, z0)) * face, amount=z1 - z0)


def cyl_y(x: float, z: float, d: float, y0: float, y1: float) -> Part:
    """Цилиндр Ø d вдоль Y."""
    c = Cylinder(d / 2, y1 - y0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    return _plane_y(x, y0, z) * c


def cyl_z(x: float, y: float, d: float, z0: float, z1: float) -> Part:
    """Цилиндр Ø d вдоль Z."""
    c = Cylinder(d / 2, z1 - z0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    return c.translate((x, y, z0))


def prism_z(points: list[tuple[float, float]], z0: float, z1: float) -> Part:
    """Многоугольник в плане (x, y), вытянутый по Z."""
    poly = Polygon(*points, align=None)
    return extrude(Plane.XY.offset(z0) * poly, amount=z1 - z0)


def prism_x(points: list[tuple[float, float]], x0: float, x1: float) -> Part:
    """Многоугольник в плоскости (y, z), вытянутый по X."""
    pl = Plane(origin=(x0, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    poly = Polygon(*points, align=None)
    return extrude(pl * poly, amount=x1 - x0)


def keep_below(part: Part, origin: tuple, normal: tuple) -> Part:
    """Оставить часть тела по ту сторону плоскости, куда не смотрит нормаль."""
    return split(part, bisect_by=Plane(origin=origin, z_dir=normal), keep=Keep.BOTTOM)


def single(part: Part) -> Solid:
    """Единственное тело детали (проверяет, что деталь не развалилась)."""
    solids = part.solids()
    if len(solids) != 1:
        raise ValueError(f"ожидалось одно тело, получено {len(solids)}")
    return solids[0]
