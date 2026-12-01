"""Картинки для проверки без графического окна: z-буфер на numpy + matplotlib.

Тени — плоские, контуры — по разрывам глубины и изломам нормалей."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from build123d import Part, Plane, section  # noqa: E402

Mesh = tuple[np.ndarray, np.ndarray]  # треугольники (m, 3, 3) и цвета (m, 3)


def mesh(part: Part, color: tuple[float, float, float], tol: float = 0.15) -> Mesh:
    """Треугольники детали и их цвет."""
    verts, tris = part.tessellate(tol, 0.3)
    v = np.array([(p.X, p.Y, p.Z) for p in verts])
    t = v[np.array(tris)]
    return t, np.tile(np.array(color, float), (len(t), 1))


def _camera(view: tuple[float, float, float]) -> np.ndarray:
    """Базис камеры: вправо, вверх, вглубь. view — откуда смотрим (от центра сцены)."""
    fwd = -np.asarray(view, float)
    fwd /= np.linalg.norm(fwd)
    right = np.cross(fwd, (0, 0, 1))
    right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    return np.stack([right, up, fwd])


def _shade(tris: np.ndarray, cam: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Нормали (развёрнуты к камере) и яркость треугольников."""
    n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    n[(n @ cam[2]) > 0] *= -1
    key = -cam[2] * 0.8 + cam[1] * 0.5 - cam[0] * 0.35
    fill = -cam[2] * 0.6 - cam[1] * 0.3 + cam[0] * 0.6
    key /= np.linalg.norm(key)
    fill /= np.linalg.norm(fill)
    light = 0.32 + 0.58 * np.clip(n @ key, 0, 1) + 0.18 * np.clip(n @ fill, 0, 1)
    return n, light


def _raster(scr: np.ndarray, depth: np.ndarray, w: int, h: int) -> np.ndarray:
    """Номер ближайшего треугольника в каждом пикселе (-1 — фон)."""
    zbuf = np.full((h, w), np.inf)
    ids = np.full((h, w), -1, int)
    for i in range(len(scr)):
        (ax, ay), (bx, by), (cx, cy) = scr[i]
        x0, x1 = max(int(min(ax, bx, cx)), 0), min(int(max(ax, bx, cx)) + 1, w - 1)
        y0, y1 = max(int(min(ay, by, cy)), 0), min(int(max(ay, by, cy)) + 1, h - 1)
        if x0 > x1 or y0 > y1:
            continue
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-9:
            continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        l1 = ((by - cy) * (gx - cx) + (cx - bx) * (gy - cy)) / den
        l2 = ((cy - ay) * (gx - cx) + (ax - cx) * (gy - cy)) / den
        l3 = 1 - l1 - l2
        inside = (l1 >= -1e-6) & (l2 >= -1e-6) & (l3 >= -1e-6)
        z = l1 * depth[i, 0] + l2 * depth[i, 1] + l3 * depth[i, 2]
        sub = zbuf[y0:y1 + 1, x0:x1 + 1]
        upd = inside & (z < sub)
        sub[upd] = z[upd]
        ids[y0:y1 + 1, x0:x1 + 1][upd] = i
    return ids, zbuf


def _outlines(ids: np.ndarray, zbuf: np.ndarray, normals: np.ndarray) -> np.ndarray:
    """Пиксели контура: край силуэта, скачок глубины или излом нормали > 30°."""
    nb = np.where(ids[..., None] >= 0, normals[np.maximum(ids, 0)], 0)
    z = np.where(np.isfinite(zbuf), zbuf, 1e6)
    edge = np.zeros(ids.shape, bool)
    for axis in (0, 1):
        both = (ids >= 0) & (np.roll(ids, 1, axis) >= 0)
        dn = both & ((nb * np.roll(nb, 1, axis)).sum(-1) < 0.86)
        dz = both & (np.abs(z - np.roll(z, 1, axis)) > 2.0)
        bg = (ids >= 0) != (np.roll(ids, 1, axis) >= 0)
        edge |= dn | dz | bg
    return edge


def render(meshes: list[Mesh], view: tuple, path: str, title: str, px: int = 1300) -> None:
    """Сохранить PNG вида сцены с направления view."""
    tris = np.concatenate([m[0] for m in meshes])
    cols = np.concatenate([m[1] for m in meshes])
    cam = _camera(view)
    normals, light = _shade(tris, cam)
    flat = tris.reshape(-1, 3)
    sx, sy, sz = flat @ cam[0], flat @ cam[1], flat @ cam[2]
    ss = 2
    span = max(np.ptp(sx), np.ptp(sy)) * 1.08
    w = h = px * ss
    scale = w / span
    x = (sx - (sx.min() + sx.max()) / 2) * scale + w / 2
    y = h / 2 - (sy - (sy.min() + sy.max()) / 2) * scale
    scr = np.stack([x, y], -1).reshape(-1, 3, 2)
    ids, zbuf = _raster(scr, sz.reshape(-1, 3), w, h)
    img = np.ones((h, w, 3)) * 0.97
    hit = ids >= 0
    img[hit] = np.clip(cols[ids[hit]] * light[ids[hit], None], 0, 1)
    img[_outlines(ids, zbuf, normals)] *= 0.35
    img = img.reshape(h // ss, ss, w // ss, ss, 3).mean((1, 3))
    fig = plt.figure(figsize=(px / 100, px / 100 + 0.4), dpi=100)
    ax = fig.add_axes((0, 0, 1, px / (px + 40)))
    ax.imshow(img)
    ax.axis("off")
    fig.text(0.5, 0.985, title, ha="center", va="top", fontsize=14)
    fig.savefig(path)
    plt.close(fig)


def section_png(parts: list[tuple[str, Part, tuple]], x: float, path: str, title: str) -> None:
    """Разрез плоскостью x = const: вид сбоку, перед колонки слева."""
    fig, ax = plt.subplots(figsize=(11, 11))
    plane = Plane(origin=(x, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    for label, part, color in parts:
        ax.fill([], [], color=color, label=label)
        cut = section(part, plane)
        for face in cut.faces():
            verts, tris = face.tessellate(0.05, 0.2)
            pts = np.array([(v.Y, v.Z) for v in verts])
            for t in tris:
                ax.fill(pts[list(t), 0], pts[list(t), 1], color=color, lw=0.3, ec=color)
            for edge in face.edges():
                e = np.array([(v.Y, v.Z) for v in edge.positions([i / 24 for i in range(25)])])
                ax.plot(e[:, 0], e[:, 1], color="k", lw=0.6)
    ax.legend(loc="center right", fontsize=10)
    ax.set_aspect("equal")
    ax.set_xlabel("Y, мм (0 — лицо)")
    ax.set_ylabel("Z, мм")
    ax.grid(alpha=0.3)
    ax.set_title(title)
    fig.savefig(path, dpi=110)
    plt.close(fig)
