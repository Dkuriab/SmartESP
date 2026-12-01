"""Упрощённые модели покупных деталей — только для картинок и проверок."""

import math

from build123d import Cone, Part, Plane, Polygon, extrude

from params import Params
from shapes import box, cyl_y, cyl_z


def _frame_points(p: Params) -> list[tuple[float, float]]:
    """Квадратная рама со срезанными углами в координатах (x, z от центра)."""
    a = p.spk_frame / 2
    c = p.spk_frame_diag / 2 * math.sqrt(2)  # |x| + |z| на срезе угла
    k = c - a
    return [(a, -k), (a, k), (k, a), (-k, a), (-a, k), (-a, -k), (-k, -a), (k, -a)]


def speaker(p: Params) -> Part:
    """Динамик: рама, подвес, корзина и магнит."""
    yf = p.y_baffle - p.spk_frame_t
    pl = Plane(origin=(0, yf, p.spk_z), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
    frame = extrude(pl * Polygon(*[(x, -z) for x, z in _frame_points(p)], align=None),
                    amount=p.spk_frame_t)
    frame += cyl_y(0, p.spk_z, p.spk_surround_d, yf - 3.0, yf)
    basket_len = p.spk_depth - p.spk_frame_t - 18
    cone = Cone(p.spk_cutout_d / 2 - 1.5, 30, basket_len, align=None)
    frame += Plane(origin=(0, p.y_baffle, p.spk_z), x_dir=(1, 0, 0), z_dir=(0, 1, 0)) * cone
    frame += cyl_y(0, p.spk_z, 62, p.y_baffle + basket_len - 0.5, p.spk_rear_y)
    return frame


def devkit_ports(p: Params) -> dict[str, Part]:
    """Гнёзда USB-C платы: «usb» (выходит наружу) и «uart» (остаётся внутри)."""
    cx, cy = p.devkit_center
    zc = p.bottom_t + p.devkit_standoff + p.pcb_t + p.usb_port_above_pcb
    yb = cy + p.devkit_l / 2
    ports = {}
    for name, off in (("usb", p.usb_offset), ("uart", p.uart_offset)):
        x = cx + off
        ports[name] = box(x - p.usb_port_w / 2, x + p.usb_port_w / 2, yb - 7.3, yb,
                          zc - p.usb_port_h / 2, zc + p.usb_port_h / 2)
    return ports


def devkit(p: Params) -> Part:
    """DevKitC-1: плата, модуль WROOM на дальнем от USB конце (антенна может
    выступать за край), два гнезда USB-C сверху и гнездо microSD снизу."""
    cx, cy = p.devkit_center
    zb = p.bottom_t + p.devkit_standoff
    zt = zb + p.pcb_t
    w, length = p.devkit_w, p.devkit_l
    kit = box(cx - w / 2, cx + w / 2, p.devkit_pcb_y0, cy + length / 2, zb, zt)
    mw = p.module_w / 2
    kit += box(cx - mw, cx + mw, cy - length / 2, cy - length / 2 + 25.5, zt, zt + 3.1)
    x0, x1, y0, y1, _, _ = p.sd_keepout
    m = p.sd_margin
    kit += box(x0 + m, x1 - m, y0 + m, y1 - m, zb - p.sd_h, zb + 0.01)
    for port in devkit_ports(p).values():
        kit += port
    return kit


def amp(p: Params) -> Part:
    zb = p.bottom_t + p.amp_standoff
    return box(p.amp_x - p.amp_w / 2, p.amp_x + p.amp_w / 2, p.amp_y - p.amp_l / 2,
               p.amp_y + p.amp_l / 2, zb, zb + p.pcb_t + 1.5)


def mic(p: Params) -> Part:
    mx, my = p.mic_center
    top = p.z_ceiling - (p.foam_squeeze - p.foam_depth)
    return cyl_z(mx, my, p.mic_d, top - p.pcb_t, top)
