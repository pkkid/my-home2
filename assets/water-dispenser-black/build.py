"""Bottom-loading water dispenser in black plastic: a head that juts out over a recess with three outlets, a drip tray, and a door below. No name on it."""
from bl.common import *
from tablekit import *


P, G = "plastic-black-satin", "screen-black-gloss"


def prism(name, w, y0, y1, z0, z1, mat, r=0.02, edge=0.004, seed=1):
    """An upright box with rounded front corners."""
    q = rounded([(-w / 2, y0), (w / 2, y0), (w / 2, y1), (-w / 2, y1)], [r, r, 0.006, 0.006], 5); o = slab(name, q, z0, z1, mat, edge=edge, seed=seed, steps=3); return o


def build():
    parts = [prism("body", 0.300, -0.140, 0.175, 0.018, 0.520, P), prism("back", 0.300, -0.030, 0.174, 0.5205, 0.735, P, r=0.006)]
    for s in (-1, 1): parts.append(box("cheek", (s * 0.1435 - 0.0065, -0.120, 0.519), (s * 0.1435 + 0.0065, -0.020, 0.736), P, bevel=0.003))
    q = [(-0.115, 0.715), (-0.150, 0.722), (-0.170, 0.742), (-0.1748, 0.775), (-0.1725, 0.930), (-0.166, 0.962), (-0.148, 0.986), (-0.118, 0.9985), (-0.080, 1.0), (0.160, 1.0), (0.172, 0.994), (0.175, 0.982), (0.175, 0.735), (0.172, 0.7255), (0.160, 0.7205), (0.02, 0.715)]; rings = []
    for x, d in ((-0.155, 0.010), (-0.1535, 0.0045), (-0.150, 0.0012), (-0.145, 0.0), (0.145, 0.0), (0.150, 0.0012), (0.1535, 0.0045), (0.155, 0.010)): rings.append([(x, y + (d if y < 0.02 else -d), z + (d if z < 0.80 else -d)) for y, z in q])
    parts.append(loft("head", rings, P, angle=40)); fuse("body", parts); d = []
    face = lambda z: -0.1748 + 0.0023 * (z - 0.775) / 0.155; tilt = math.atan2(0.0023, 0.155)
    o = box("panel", (-0.118, -0.0012, -0.066), (0.118, 0.0012, 0.066), G, bevel=0.0010); o.data.transform(Matrix.Translation((0, face(0.850) - 0.0006, 0.850)) @ Matrix.Rotation(-tilt, 4, "X")); d.append(o)
    for x in (-0.058, 0.0, 0.058): d.append(place(turned("button", [(0, 0.0020), (0.0085, 0.0020), (0.0105, 0.0012), (0.0110, 0)], "plastic-charcoal-shell", segments=24), (x, face(0.812) - 0.0016, 0.812), (0, -1, 0)))
    for x in (-0.030, -0.010, 0.010, 0.030): d.append(place(lathe("light", [(0, 0.0006), (0.0022, 0.0005), (0.0025, 0)], "plastic-silver-gray", segments=12), (x, face(0.846) - 0.0017, 0.846), (0, -1, 0)))
    for x in (-0.058, 0.0, 0.058): d.append(place(turned("outlet", [(0.0045, 0.012), (0.0050, 0.0), (0.0085, 0.0), (0.0100, 0.012), (0.0135, 0.020), (0.0140, 0.040)][::-1], "plastic-charcoal-shell", segments=20), (x, -0.095, 0.684)))
    d.append(prism("tray", 0.262, -0.158, -0.034, 0.5195, 0.534, "plastic-black-matte", r=0.018, edge=0.003)); n = 15
    for i in range(n): x = -0.110 + 0.220 * i / (n - 1); d.append(board("grate", (x - 0.0032, -0.146, 0.5336), (x + 0.0032, -0.042, 0.5362), "plastic-charcoal-shell", "y", i, bevel=0.0008))
    d.append(prism("door", 0.284, -0.1465, -0.136, 0.052, 0.500, P, r=0.004, edge=0.003)); d.append(board("grip", (-0.060, -0.1480, 0.478), (0.060, -0.1440, 0.4925), "plastic-black-matte", "x", 1, bevel=0.0015))
    for sx in (-1, 1):
        for y in (-0.105, 0.140): d.append(place(lathe("foot", [(0, 0), (0.015, 0), (0.016, 0.003), (0.012, 0.019)], "rubber-black", segments=16), (sx * 0.115, y, 0)))
    fuse("details", d)
