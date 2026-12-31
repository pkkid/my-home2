"""White hall tree: a dark wooden top over two cubbies, a boarded back with five black hooks, and a dark wooden bench over two rows of shoe cubbies."""
from shapes import *

W, D, H, P, T = 0.650, 0.190, 1.800, "paint-trim-white", "wood-walnut-espresso"


def build():
    p = []; f, b = -D, D; F2 = b - 0.300
    for s in (-1, 1):                                             # sides: deep at the bench, narrow at the hooks, deep again above, with curves between
        q = [(b, 0), (f + 0.012, 0), (f + 0.012, 0.428)]; q += smooth_line([(f + 0.012, 0.428), (f + 0.030, 0.470), (b - 0.170, 0.560), (b - 0.115, 0.680)], 10)[1:] + [(b - 0.115, 1.180)] + smooth_line([(b - 0.115, 1.180), (b - 0.135, 1.290), (b - 0.220, 1.370), (F2, 1.420)], 10)[1:] + [(F2, H - 0.024), (b, H - 0.024)]
        o = extrude("side", [(y, z) for y, z in q], 0.022, P, axis="x", at=(W - 0.032) if s > 0 else (-W + 0.010), bevel=0.002); world_uv(o); p.append(o)
    x = W - 0.030; p.append(board("top", (-W, F2 - 0.024, H - 0.024), (W, b, H), T, "x", 0.004, 1)); p.append(board("bench", (-W, f - 0.006, 0.428), (W, b - 0.014, 0.456), T, "x", 0.005, 2))
    p += [box("shelf", (-x, F2 + 0.004, 1.420), (x, b - 0.012, 1.440), P, 0.0015), box("divide", (-0.010, F2 + 0.006, 1.440), (0.010, b - 0.012, H - 0.024), P, 0.0015), box("mid", (-x, f + 0.022, 0.226), (x, b - 0.012, 0.242), P, 0.0015), box("low", (-x, f + 0.022, 0.026), (x, b - 0.012, 0.042), P, 0.0015), box("kick", (-x, f + 0.036, 0), (x, f + 0.052, 0.027), P, 0.001)]
    p += [box("post", (c - 0.008, f + 0.022, 0.042), (c + 0.008, b - 0.012, 0.428), P, 0.0015) for c in (-x / 2, 0, x / 2)]; n = 13; w = 2 * x / n
    p += [box("plank", (-x + i * w + 0.0010, b - 0.012, 0.030), (-x + (i + 1) * w - 0.0010, b, H - 0.024), P, 0.0022) for i in range(n)] + [box("rail", (-x, b - 0.030, 1.210), (x, b - 0.011, 1.300), P, 0.003)]
    for o in p:
        if o.data.materials[0].name.startswith("paint"): world_uv(o)
    fuse("hall-tree", p); h = []; M = "metal-black-powder"; y = b - 0.030
    for i in range(5):
        c = -0.40 + 0.20 * i; h.append(box("plate", (c - 0.011, y - 0.003, 1.222), (c + 0.011, y, 1.288), M, 0.0012)); world_uv(h[-1]); h += [rod("hook", bend([(c, y - 0.002, 1.272), (c, y - 0.045, 1.276), (c, y - 0.066, 1.296), (c, y - 0.064, 1.318)], 6), 0.0042, M, 8), rod("hook", bend([(c, y - 0.002, 1.240), (c, y - 0.026, 1.228), (c, y - 0.040, 1.238), (c, y - 0.040, 1.256)], 6), 0.0042, M, 8)]
    for o in h: o["role"] = "shell"
    fuse("hooks", h)
