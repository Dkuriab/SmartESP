"""Крышка дна с креплением плат и крышка кармана микрофона."""

from build123d import Cone, Part

from params import Params
from shapes import box, cyl_z, keep_below, rrect_z, single


def _cradle(p: Params, cx: float, cy: float, w: float, length: float, standoff: float,
            front_inset: float = 0.0) -> Part:
    """Четыре угловые стойки: полочка заходит под угол платы на post_ledge с каждого
    края, бортик снаружи поднимается на 2 мм выше платы. front_inset — на столько
    передний край самой платы дальше переднего края габарита (выступ антенны).
    Плату фиксировать каплей термоклея или двусторонним скотчем."""
    z0, zb = p.bottom_t, p.bottom_t + standoff
    led, g = p.post_ledge, p.post_guide
    y0, y1 = cy - length / 2 + front_inset, cy + length / 2
    y_room = p.y_back_in - p.fit - y1
    posts = None
    for x, sx in ((cx - w / 2, -1), (cx + w / 2, 1)):
        for y, sy in ((y0, -1), (y1, 1)):
            out_y = g if sy < 0 or y_room >= g + 0.3 else 0.0
            ys = sorted((y - sy * led, y + sy * out_y))
            ys[1] = min(ys[1], p.y_back_in - p.fit)  # не выходить за край крышки
            xs = sorted((x - sx * led, x + sx * g))
            post = box(xs[0], xs[1], ys[0], ys[1], z0 - 0.1, zb + p.pcb_t + 2)
            posts = post if posts is None else posts + post
    c = 0.3
    posts -= box(cx - w / 2 - c, cx + w / 2 + c, y0 - c, y1 + c, zb, zb + 20)
    return posts


def _countersink(x: float, y: float, p: Params) -> Part:
    """Потай M3 со стороны дна (раструб к столу печатается без поддержек)."""
    h = (p.m3_csk_d - p.m3_clear_d) / 2 + 0.5
    cone = Cone(p.m3_csk_d / 2 + 0.5, p.m3_clear_d / 2, h)
    return cone.translate((x, y, h / 2 - 0.5))


def bottom_plate(p: Params) -> Part:
    """Крышка отсека электроники: 4 винта M3 потай, гнёзда ножек, вентиляция,
    стойки под DevKit и усилитель."""
    t, f = p.bottom_t, p.fit
    y0, y1 = p.y_seat - t - 1, p.y_back_in - f
    plate = rrect_z(0, (y0 + y1) / 2, 2 * (p.inner_half - f), y1 - y0, p.r_inner - f, 0, t)
    plate = keep_below(plate, (0, p.y_seat + f, 0), (0, -1, 1))
    for x, y in p.plate_screws:
        plate -= cyl_z(x, y, p.m3_clear_d, -1, t + 1) + _countersink(x, y, p)
    fx = p.inner_half - 12
    for y in (p.y_seat + 22, p.y_back_in - 22):
        for sx in (-1, 1):
            plate -= cyl_z(sx * fx, y, p.foot_d, -1, p.foot_depth)
    dx, dy = p.devkit_center
    for i in range(p.vent_count):
        x = dx + (i - (p.vent_count - 1) / 2) * 5
        plate -= rrect_z(x, dy + 2, p.vent_w, p.vent_l, p.vent_w / 2 - 0.01, -1, t + 1)
    plate += _cradle(p, dx, dy, p.devkit_w, p.devkit_l, p.devkit_standoff, p.devkit_antenna_overhang)
    plate += _cradle(p, p.amp_x, p.amp_y, p.amp_w, p.amp_l, p.amp_standoff)
    plate -= box(*p.sd_keepout)  # под гнездом microSD — ничего
    return single(plate)


def mic_cover(p: Params) -> Part:
    """Крышка кармана микрофона: пластина на наружную грань кармана и пробка
    в проём. Вклеивается после установки микрофона — карман герметичен."""
    mx, _ = p.mic_center
    pk, ph, mw, zc, f = p.mic_pocket, p.mic_pocket_h, p.mic_wall, p.z_ceiling, p.fit
    y0, yb = p.y_back_in - pk, p.y_back_in
    xo = mx + pk / 2 + mw
    cover = box(xo, xo + 1.6, y0 - mw, yb - f, zc - ph - mw, zc - f)
    cover += box(mx + pk / 2 + 0.5, xo + 0.1, y0 + f, yb - f, zc - ph + f, zc - f)
    return single(cover)
