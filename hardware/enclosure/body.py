"""Корпус: стенки, крыша, задняя стенка, перегородка. Печать — задней стенкой на стол."""

from build123d import Align, Axis, Box, Part, Plane, RectangleRounded, fillet, loft

from body_details import corner_blocks, mic_duct, screw_holes, usb_and_holes
from params import Params
from shapes import box, keep_below, rrect_y, rrect_z, single


def outer_shell(p: Params) -> Part:
    """Скруглённый куб. Рёбра у задней стенки (на столе при печати) получают
    касательную фаску 45° вместо нижней части скругления — без нависаний."""
    s = p.size
    b = Box(s, s, s, align=(Align.CENTER, Align.MIN, Align.MIN))
    b = fillet(b.edges().filter_by(Axis.Z), p.r_vertical)
    b = fillet(b.edges().group_by(Axis.Z)[-1] + b.edges().group_by(Axis.Z)[0], p.r_edge)
    k = 2 - 2**0.5  # где касательная под 45° пересекает грань, в долях радиуса
    rv, re = p.r_vertical * k, p.r_edge * k
    b = keep_below(b, (p.half, s - rv, 0), (1, 1, 0))
    b = keep_below(b, (-p.half, s - rv, 0), (-1, 1, 0))
    b = keep_below(b, (0, s - re, s), (0, 1, 1))
    b = keep_below(b, (0, s - re, 0), (0, 1, -1))
    return b


def _w2(p: Params, grow: float, y: float):
    """Сечение опорного уступа (проём минус уступ), расширенное на grow."""
    w = 2 * (p.open_half_w - p.seat_w + grow)
    z0, z1 = p.open_z0 + p.seat_w - grow, p.open_z1 - p.seat_w + grow
    pl = Plane(origin=(0, y, (z0 + z1) / 2), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
    return pl * RectangleRounded(w, z1 - z0, p.front_opening_r + grow)


def interior(p: Params) -> Part:
    """Полость: за уступом сечение расширяется под 45° до стенок (печатается без поддержек)."""
    grow = p.inner_half + 2
    flare = loft([_w2(p, 0, p.y_seat), _w2(p, grow, p.y_seat + grow)])
    flare += rrect_y(0, p.half, 2 * (p.inner_half + grow), 2 * p.size, 1, p.y_seat + grow - 0.01, p.size)
    room = rrect_z(0, (p.y_seat + p.y_back_in) / 2, 2 * p.inner_half, p.y_back_in - p.y_seat, p.r_inner,
                   p.bottom_t, p.z_ceiling)
    return room & flare


def bottom_opening(p: Params) -> Part:
    """Проём под крышку дна; передний край — фаска 45° (свес корпуса печатается)."""
    y0 = p.y_seat - p.bottom_t - 1
    o = rrect_z(0, (y0 + p.y_back_in) / 2, 2 * p.inner_half, p.y_back_in - y0, p.r_inner, -1, p.bottom_t)
    return keep_below(o, (0, p.y_seat, 0), (0, -1, 1))


def body(p: Params) -> Part:
    """Корпус целиком."""
    b = outer_shell(p)
    b -= rrect_y(0, (p.open_z0 + p.open_z1) / 2, 2 * p.open_half_w, p.open_z1 - p.open_z0,
                 p.front_opening_r, -1, p.y_seat)
    b -= interior(p)
    b -= bottom_opening(p)
    b += box(-p.inner_half - 0.5, p.inner_half + 0.5, p.y_seat, p.y_back_in + 0.5, p.z_div0, p.z_div1)
    b += box(-p.brace_t / 2, p.brace_t / 2, p.spk_rear_y + p.brace_gap, p.y_back_in + 0.5,
             p.z_div1 - 0.5, p.z_ceiling + 0.5)
    b += corner_blocks(p)
    b = mic_duct(p, b)
    b -= screw_holes(p)
    b -= usb_and_holes(p)
    return single(b & outer_shell(p))  # внутренние детали не выступают наружу
