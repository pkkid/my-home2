"""Low table of the same set: four boards, a set-back apron, and flat legs that lean out."""
from bl.common import *
from deckset import *


def build():
    w, d, h = 0.46, 0.23, 0.43; parts = []; b = (2 * d - 3 * 0.0035) / 4
    for i in range(4): y = -d + i * (b + 0.0035); parts.append(plank("board", (-w, y, h - 0.026), (w, y + b, h), LUMBER, (1, 0, 0), 40 + i, bevel=0.005))
    for s in (-1, 1):
        for t in (-1, 1):
            y0, y1 = sorted((t * (d - 0.018), t * (d - 0.050))); f = [(s * 0.398, 0.0), (s * 0.448, 0.0), (s * 0.4445, 0.240), (s * 0.4400, h - 0.0264), (s * 0.3560, h - 0.0264), (s * 0.3640, 0.280)]
            parts.append(lay(extrude("leg", f, y1 - y0, LUMBER, axis="y", at=y0, bevel=0.005), (0, 0, 1), 50 + s + 3 * t)); face = t * (d - 0.018)
            for x, z in ((0.412, 0.368), (0.384, 0.338)): parts += bolt((s * x, face - t * 0.0002, z), (0, t, 0))
        x0, x1 = sorted((s * 0.374, s * 0.398)); parts.append(plank("end", (x0, -d + 0.0505, 0.318), (x1, d - 0.0505, h - 0.0264), LUMBER, (0, 1, 0), 60 + s))
    for t in (-1, 1):
        y0, y1 = sorted((t * (d - 0.026), t * (d - 0.050))); parts.append(plank("apron", (-0.3590, y0, 0.318), (0.3590, y1, h - 0.0264), LUMBER, (1, 0, 0), 70 + t))
    badge = lathe("badge", [(0.0205, 0.0), (0.0205, 0.0008), (0.0192, 0.0014), (0.0178, 0.0011), (0, 0.0011)], "metal-aluminum-satin", segments=32, role="shell"); badge.data.transform(Matrix.Diagonal((1, 0.56, 1, 1))); parts.append(place(badge, (0, -d + 0.0259, 0.361), (0, -1, 0)))
    fuse("table", parts)
