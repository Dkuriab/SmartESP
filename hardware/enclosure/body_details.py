"""Детали корпуса: угловые блоки под винты, карман микрофона с каналом, вырезы."""

from build123d import Part

from params import Params
from shapes import box, cyl_y, cyl_z, prism_x, prism_z, rrect_y


def _mirror_x(points: list[tuple[float, float]]) -> list[tuple[float, float]]:
    return [(-x, y) for x, y in reversed(points)]


def _front_block(p: Params, z0: float, z1: float, length: float) -> Part:
    """Пара блоков у лицевого уступа (слева и справа). Задний торец — фаска 45°
    к боковой стенке, чтобы при печати задней стенкой вниз не было свеса."""
    x0 = abs(p.baffle_screws[0][0]) - 4.5
    xw = p.inner_half + 0.5
    y0 = p.y_seat
    pts = [(x0, y0), (xw, y0), (xw, y0 + length + (xw - x0)), (x0, y0 + length)]
    return prism_z(pts, z0, z1) + prism_z(_mirror_x(pts), z0, z1)


def corner_blocks(p: Params) -> Part:
    """Блоки под вставки M3: винты дефлектора (4) и винты крышки дна (4)."""
    z_top = p.baffle_screws[2][1]
    z_bot = p.baffle_screws[0][1]
    blocks = _front_block(p, z_top - 5, p.z_ceiling + 0.5, p.block_len)
    bottom_h = max(z_bot + 5, p.bottom_t + p.m3_insert_len + p.m3_tip_len + 1)
    blocks += _front_block(p, p.bottom_t, bottom_h, p.block_len)
    for sx in (-1, 1):
        xs = sorted((sx * (p.inner_half - 13), sx * (p.inner_half + 0.5)))
        blocks += box(xs[0], xs[1], p.y_back_in - 14, p.y_back_in + 0.5,
                      p.bottom_t, p.bottom_t + p.m3_insert_len + p.m3_tip_len + 1)
    return blocks


def screw_holes(p: Params) -> Part:
    """Отверстия под вставки M3 (с продолжением под кончик винта)."""
    holes = None
    ins, tip = p.m3_insert_len, p.m3_tip_len
    for x, z in p.baffle_screws:
        h = cyl_y(x, z, p.m3_insert_d, p.y_seat - 0.1, p.y_seat + ins)
        h += cyl_y(x, z, p.m3_tip_d, p.y_seat, p.y_seat + ins + tip)
        holes = h if holes is None else holes + h
    for x, y in p.plate_screws:
        holes += cyl_z(x, y, p.m3_insert_d, p.bottom_t - 0.1, p.bottom_t + ins)
        holes += cyl_z(x, y, p.m3_tip_d, p.bottom_t, p.bottom_t + ins + tip)
    return holes


def _rails(p: Params, y0: float, y1: float, z0: float, h: float) -> Part:
    """Две треугольные полки 45° по дну кармана: на них лежит плата микрофона."""
    x0, x1 = -p.mic_pocket / 2, p.mic_pocket / 2
    front = prism_x([(y0, z0), (y0 + h, z0), (y0, z0 + h)], x0, x1)
    back = prism_x([(y1, z0), (y1, z0 + h), (y1 - h, z0)], x0, x1)
    return front + back


def mic_duct(p: Params, b: Part) -> Part:
    """Закрытый карман микрофона под крышей у задней стенки и канал проводов
    вниз в отсек. Карман открыт вбок (+X) под крышку mic_cover."""
    mx, _ = p.mic_center
    pk, ph, mw, zc = p.mic_pocket, p.mic_pocket_h, p.mic_wall, p.z_ceiling
    yb = p.y_back_in
    y0 = yb - pk
    dw, dd = p.duct_w, p.duct_d
    b += box(mx - pk / 2 - mw, mx + pk / 2 + mw, y0 - mw, yb + 0.5, zc - ph - mw, zc + 0.5)
    b += box(mx - dw / 2 - mw, mx + dw / 2 + mw, yb - dd - mw, yb + 0.5, p.z_div1 - 0.5, zc - ph)
    b -= box(mx - pk / 2, mx + pk / 2, y0, yb, zc - ph, zc)
    b -= box(mx + pk / 2 - 0.1, mx + pk / 2 + mw + 0.1, y0, yb, zc - ph, zc)
    pcb_bottom = zc - (p.foam_squeeze - p.foam_depth) - p.pcb_t
    b += _rails(p, y0, yb, zc - ph, pcb_bottom - (zc - ph)).translate((mx, 0, 0))
    b -= box(mx - dw / 2, mx + dw / 2, yb - dd, yb, p.z_div0 - 1, pcb_bottom + 0.01)
    b -= cyl_z(mx, p.mic_center[1], p.mic_hole_d, zc - 1, p.size + 1)
    b -= cyl_z(mx, p.mic_center[1], p.foam_d, zc - 0.01, zc + p.foam_depth)
    return b


def usb_and_holes(p: Params) -> Part:
    """Вырез USB-C с углублением под штекер снаружи и пазом под торец платы
    изнутри (паз открыт вниз — плата въезжает в него вместе с крышкой дна),
    отверстие провода динамика."""
    z = p.usb_port_z
    cut = rrect_y(p.usb_x, z, p.usb_cut_w, p.usb_cut_h, 1.6, p.y_back_in - 1, p.size + 1)
    cut += rrect_y(p.usb_x, z, p.usb_recess_w, p.usb_recess_h, 2.5,
                   p.size - p.usb_recess_depth, p.size + 1)
    dx, _ = p.devkit_center
    groove_w = p.devkit_w + 5  # плата и угловые стойки крышки дна
    cut += box(dx - groove_w / 2, dx + groove_w / 2, p.y_back_in - 0.1, p.y_back_in + p.usb_wall_relief,
               p.bottom_t - 0.1, z + p.usb_port_h / 2 + 0.6)
    cut += cyl_z(p.wire_hole_x, p.wire_hole_y, p.wire_hole_d, p.z_div0 - 1, p.z_div1 + 1)
    return cut
