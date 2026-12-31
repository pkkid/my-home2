"""Porch armchair: woven brown resin over a thin frame, arms that sweep up into the sides, an arched apron, wound legs, and a boxed blue pad with piping."""
from porchkit import *

WEAVE, WIND, CLOTH = "wicker-resin-brown", "wicker-wrap-brown", "cloth-canvas-sky"


def arm(s):
    """The front leg goes up, bends back over the arm, and ends at the back."""
    return bend([(s * 0.250, -0.276, 0.0), (s * 0.259, -0.268, 0.20), (s * 0.268, -0.258, 0.44), (s * 0.2725, -0.248, 0.565), (s * 0.2735, -0.222, 0.606), (s * 0.2740, -0.140, 0.648), (s * 0.2700, -0.020, 0.686), (s * 0.2590, 0.110, 0.707), (s * 0.2270, 0.241, 0.713)], 5)


def at(line, y):
    """The point of the arm over a given depth."""
    return min((p for p in line if p.z > 0.5), key=lambda p: abs(p.y - y))


def build():
    parts = []; ease = lambda t: t * t * (3 - 2 * t)
    for s in (-1, 1):
        line = arm(s); parts.append(pole("leg", line, [0.0125] * 6 + [0.0120] * (len(line) - 6), WIND, 10))
        parts.append(lathe("glide", [(0, 0), (0.0110, 0), (0.0120, 0.003), (0.0120, 0.006)], "plastic-black-matte", segments=12, role="shell")); parts[-1].data.transform(Matrix.Translation((s * 0.250, -0.276, 0)))
        back = bend([(s * 0.236, 0.268, 0.0), (s * 0.229, 0.236, 0.20), (s * 0.224, 0.206, 0.40), (s * 0.2245, 0.222, 0.60), (s * 0.2250, 0.268, 0.865)], 4); parts.append(pole("stile", back, 0.0115, WIND, 10))
        # the side: from the apron up to the arm, bulging a little
        rows = []; n, m = 14, 10; ys = [-0.262 + (0.214 + 0.262) * i / n for i in range(n + 1)]
        for j in range(m + 1):
            v = j / m; row = []
            for i, y in enumerate(ys):
                t = i / n; top = at(line, y); low = 0.190 + 0.034 * math.sin(math.pi * t); z = low + (top.z - 0.004 - low) * v; x0 = 0.257 - 0.033 * t; x = x0 + (abs(top.x) - x0) * v + 0.012 * math.sin(math.pi * t) * math.sin(math.pi * v * 0.8); row.append((s * x, y, z))
            rows.append(row if s > 0 else row[::-1])
        parts.append(grid_panel("side", rows, WEAVE, 0.010, (0.31 * s, 0.17)))
    # the back: gently hollow, edges wound around the frame
    B = lambda x, z: (x, 0.206 + 0.016 * (z - 0.40) / 0.2 * (z < 0.6) + (0.016 + 0.046 * (z - 0.60) / 0.265) * (z >= 0.6) + 0.010 * (1 - (x / 0.224) ** 2) * min(1, (z - 0.38) / 0.1), z); nx, zs = 12, [0.385 + 0.480 * j / 14 for j in range(15)]
    parts.append(grid_panel("back", [[tuple(Vector(B(-0.222 + 0.444 * i / nx, z)) - Vector((0, 0.006, 0))) for i in range(nx + 1)] for z in zs], WEAVE, 0.012, (0.05, 0.4)))
    parts.append(pole("top", [tuple(Vector(B(-0.222 + 0.444 * i / nx, 0.868)) + Vector((0, 0, 0.0))) for i in range(nx + 1)], 0.0115, WIND, 10))
    for s in (-1, 1): parts.append(lathe("corner", [(0, -0.0118), (0.008, -0.0085), (0.0118, 0), (0.008, 0.0085), (0, 0.0118)], WIND, segments=10, role="shell")); parts[-1].data.transform(Matrix.Translation(B(s * 0.224, 0.8675)))
    # apron in front and behind, arched
    for front, y, sgn in ((1, -0.268, 1), (0, 0.216, -1)):
        half = 0.256 if front else 0.226; rows = []
        for j in range(7):
            v = j / 6; rows.append([(sgn * (-half + 2 * half * i / 12), y - sgn * 0.010 * math.sin(math.pi * i / 12) * (0.4 + 0.6 * v) + 0.006 * v * front, (0.190 + 0.032 * math.sin(math.pi * i / 12)) * (1 - v) + 0.392 * v) for i in range(13)])
        parts.append(grid_panel("apron", rows, WEAVE, 0.010, (0.13 * front, 0.23)))
    # seat: woven deck with a wound front edge
    deck = [[((-0.250 + 0.500 * i / 8) * (1 - 0.13 * (y + 0.262) / 0.476), y, 0.391 - 0.004 * math.sin(math.pi * i / 8)) for i in range(9)] for y in (-0.262, -0.14, 0.0, 0.12, 0.214)]; parts.append(grid_panel("deck", deck, WEAVE, 0.008)); parts.append(pole("edge", [(-0.256 + 0.512 * i / 12, -0.264 - 0.010 * math.sin(math.pi * i / 12), 0.388) for i in range(13)], 0.0095, WIND, 10))
    fuse("chair", parts)
    # the pad: boxed, piping around both edges, a little soft
    from mathutils import noise
    w, d, h = 0.448, 0.436, 0.046; z0, y0 = 0.396, -0.040; soft = lambda x, y, z: (0.0022 * noise.noise(Vector((x * 7, y * 7, z * 9 + 3))))
    pad = pillow_box("pad", (w, d), h, CLOTH, crown=0.007, edge=0.006, cells=0.030, corner=0.026, bulge=0.003, wrinkle=0.0022, seed=4); ring = outline(w / 2, d / 2, 0.028, 6); cloth = [pad]
    big = []
    for a, b in zip(ring, ring[1:] + ring[:1]):
        k = max(1, round(math.dist(a, b) / 0.045)); big += [(a[0] + (b[0] - a[0]) * i / k, a[1] + (b[1] - a[1]) * i / k) for i in range(k)]
    for z in (0.0045, h - 0.0045): cloth.append(pole("piping", [(x * 1.002, y * 1.002, z + soft(x, y, z) * 0.5) for x, y in big], 0.0027, CLOTH, 6, along=True, closed=True))
    for o in cloth: o.data.transform(Matrix.Translation((0, y0, z0)))
    fuse("cushion", cloth)
