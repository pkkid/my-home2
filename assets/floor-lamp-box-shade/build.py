"""Floor lamp: a black tapering square post with an orange glass disc, a brushed knob and a silver band, on a flat steel plate, with a box shade."""
from bl.common import *
from lampkit import *

SILVER, BLACK = "metal-aluminum-satin", "plastic-black-satin"
B, T = 0.022, 1.235                                         # post, from and to
half = lambda z: 0.0455 + (0.0535 - 0.0455) * (z - B) / (T - B)


def oval(at, a, b, depth, mat, segments=32):
    """A polished glass cabochon on the front of the post."""
    o = lathe("cabochon", [(1.0, 0), (0.985, 0.12), (0.93, 0.36), (0.82, 0.60), (0.64, 0.80), (0.42, 0.93), (0.20, 0.985), (0, 1.0)], mat, segments=segments); o.data.transform(Matrix.Translation(at) @ Matrix.Rotation(math.radians(90), 4, "X") @ Matrix.Diagonal((a, b, depth, 1))); o.data.update(); smooth(o, 80); world_uv(o); return o


def build():
    prism("base", [(0, 0.1235, 0.1235), (0.0010, 0.125, 0.125), (0.0100, 0.125, 0.125), (0.0112, 0.1238, 0.1238)], SILVER, r=0.0025, corner=2); prism("collar", [(0.0110, 0.0395, 0.0395), (B, 0.0395, 0.0395)], SILVER, r=0.002, corner=2)
    prism("post", [(B - 0.001, half(B) - 0.001, half(B) - 0.001), (B, half(B), half(B)), (0.76, half(0.76), half(0.76)), (T - 0.002, half(T), half(T)), (T, half(T) - 0.002, half(T) - 0.002)], BLACK, r=0.0030, corner=3)
    y = lambda z: -half(z); parts = []
    rim = [(math.cos(a) * 0.0420, y(1.145 + math.sin(a) * 0.0420) - 0.0004, 1.145 + math.sin(a) * 0.0420) for a in (2 * math.pi * i / 28 for i in range(29))]; oval((0, y(1.145) + 0.0010, 1.145), 0.0412, 0.0412, 0.0085, "glass-orange")
    parts.append(rod("rim", rim, 0.0014, BLACK, segments=6, caps=False))
    knob = lathe("knob", [(0, -0.003), (0.0070, -0.003), (0.0070, 0.0030), (0.0135, 0.0035), (0.0150, 0.0050), (0.0150, 0.0150), (0.0138, 0.0168), (0.0080, 0.0178), (0, 0.0180)], SILVER, segments=28, role="dynamic"); smooth(knob, 40); parts.append(place(knob, (-0.022, y(1.038), 1.038), (0, -1, 0)))
    h = half(0.785); parts.append(prism("band", [(0.7795, h - 0.001, h - 0.001), (0.7797, h + 0.0016, h + 0.0016), (0.7885, h + 0.0017, h + 0.0017), (0.7886, h - 0.001, h - 0.001)], SILVER, r=0.0035, corner=3, role="dynamic"))
    neck = turned("neck", [(0.030, T - 0.0005), (0.030, T + 0.003), (0.0270, T + 0.005), (0.0110, T + 0.007), (0.0105, T + 0.045), (0.0145, T + 0.048), (0.0145, T + 0.053), (0.0070, T + 0.056), (0.0070, T + 0.072)], SILVER, segments=24, role="dynamic"); smooth(neck, 35); parts.append(neck)
    zs = T + 0.110; parts += socket((0, 0, zs), mat=SILVER); bulb("bulb", (0, 0, zs + 0.002), size=1.0, segments=16)
    top = 1.572; parts += [harp(T + 0.058, top, mat=SILVER)]; r = spider(top, (0.1, 0.1), mat=SILVER)[0]; parts.append(r)
    for sx in (1, -1): parts.append(rod("spider", [(sx * 0.008, 0, top), (sx * 0.2075, 0, top + 0.004)], 0.0016, SILVER, segments=6))
    for sy in (1, -1): parts.append(rod("spider", [(0, sy * 0.008, top), (0, sy * 0.1225, top + 0.004)], 0.0016, SILVER, segments=6))
    parts.append(turned("finial", [(0.0035, top), (0.0080, top + 0.0015), (0.0080, top + 0.0045), (0.0045, top + 0.0065), (0.0045, top + 0.0095), (0.0085, top + 0.0130), (0.0100, top + 0.0185), (0.0085, top + 0.0235), (0.0050, top + 0.0270), (0, top + 0.0280)], SILVER, segments=16, role="dynamic")); fuse("fittings", parts)
    rows = lambda zs, e=0: [[(x, y, z) for x, y in outline(0.2095 + e - 0.004 * (z - 1.30) / 0.28, 0.1245 + e - 0.003 * (z - 1.30) / 0.28, 0.0050, side=3, corner=3)] for z in zs]
    shell("shade", rows([1.300, 1.345, 1.440, 1.535, 1.580]), "fabric-shade-cream", thick=0.0014, wrap=True, angle=42)
    fuse("shade-hems", [band("hem", rows(z), "fabric-shade-cream", out=0.0008, thick=0.0008) for z in ((1.3002, 1.3060, 1.3120), (1.5680, 1.5740, 1.5798))])
