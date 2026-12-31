"""Wicker box table: woven sides and top on a wound frame, short legs, and a clear glass sheet on four soft discs."""
from bl.common import *
from porchkit import *

WEAVE, WIND = "wicker-resin-brown", "wicker-wrap-brown"


def build():
    a, top, low, parts = 0.2125, 0.401, 0.092, []
    for s in (-1, 1):
        for t in (-1, 1):
            parts.append(pole("leg", [(s * a, t * a, 0.004), (s * a, t * a, 0.2), (s * a, t * a, top - 0.004)], 0.0118, WIND, 10)); g = lathe("glide", [(0, 0), (0.0100, 0), (0.0112, 0.003), (0.0112, 0.005)], "plastic-black-matte", segments=12, role="shell"); g.data.transform(Matrix.Translation((s * a, t * a, 0))); parts.append(g)
    for k in range(4):
        M = Matrix.Rotation(math.pi / 2 * k, 4, "Z"); new = [grid_panel("side", [[(-a + 2 * a * i / 8, -a - 0.006 - 0.0025 * math.sin(math.pi * i / 8), low + (top - 0.006 - low) * j / 5 + (1 - j / 5) * 0.010 * math.sin(math.pi * i / 8)) for i in range(9)] for j in range(6)], WEAVE, 0.010, (0.27 * k, 0.11 * k))]
        new.append(pole("rim", [(-a, -a - 0.001, top), (0, -a - 0.0035, top), (a, -a - 0.001, top)], 0.0095, WIND, 10)); parts += turn_all(new, M)
    for s in (-1, 1):
        for t in (-1, 1): c = lathe("corner", [(0, -0.0110), (0.0085, -0.0080), (0.0122, 0), (0.0085, 0.0075), (0, 0.0102)], WIND, segments=12, role="shell"); c.data.transform(Matrix.Translation((s * a, t * a, top))); parts.append(c)
    parts.append(grid_panel("deck", [[(-a + 2 * a * i / 6, -a + 2 * a * j / 6, top + 0.002 - 0.002 * math.sin(math.pi * i / 6) * math.sin(math.pi * j / 6)) for i in range(7)] for j in range(7)], WEAVE, 0.008, (0.1, 0.2)))
    fuse("table", parts)
    g0, g1 = 0.4145, 0.4200; w = 0.2215; r = 0.006
    disc = [lathe("disc", [(0.0125, top + 0.004), (0.0135, top + 0.006), (0.0128, g0 - 0.0002), (0, g0 - 0.0002)], "silicone-white", segments=20, role="dynamic") for _ in range(4)]
    for o, (s, t) in zip(disc, ((-1, -1), (1, -1), (1, 1), (-1, 1))): o.data.transform(Matrix.Translation((s * 0.176, t * 0.176, 0)))
    fuse("discs", disc)
    ring = outline(w, w, r, 4); pane("glass", [(x, y, g1) for x, y in ring])
    edge = sheet("glass-edge", [[(x, y, z) for x, y in ring] for z in (g0, g1)], "glass-edge-aqua", thick=0.0006, wrap=True, role="dynamic", angle=30)
