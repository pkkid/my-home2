"""Hand tools that hang on a board: x across, z up, their backs at y = 0, the viewer at -y. Every function returns a list of parts; z = 0 is where the hook holds them."""
import sys
from bl.common import *
from famkit import *

STEEL, K, M = "steel-brushed", "plastic-black-satin", "plastic-black-matte"; RED, YEL = "plastic-red-gloss", "plastic-yellow-gloss"


def flat(pts, t, mat, y=0.0, edge=0.0008, steps=1):
    """A flat part cut from sheet: pts are (x, z), its front at y - t."""
    o = slab("flat", pts, 0, t, mat, edge=edge, steps=steps); o.data.transform(Matrix.Translation((0, y, 0)) @ Matrix.Rotation(math.radians(90), 4, "X")); return o


def vial(x, z, w, y, upright=False):
    """A yellow-green tube with a bubble and two black lines."""
    d = Vector((0, 0, 1)) if upright else Vector((1, 0, 0)); c = Vector((x, y, z)); out = [paint(rod("vial", [c - d * w / 2, c + d * w / 2], 0.0046, PAINTED, segments=12), "lime")]
    for s in (-1, 1): out.append(rod("line", [c + d * s * w * 0.17 - d * 0.0005, c + d * s * w * 0.17 + d * 0.0005], 0.0048, "rubber-black", segments=12))
    out.append(paint(ball(c + Vector((0, -0.0024, 0)) + d * 0.001, 0.0028, None, PAINTED, 10, 6, (1.7, 0.9, 0.9) if not upright else (0.9, 0.9, 1.7)), "white")); return out


def red_level():
    L, w, t = 0.228, 0.040, 0.020; z = lambda a: 0.012 - a; o = [flat(rounded([(-w / 2, z(L)), (w / 2, z(L)), (w / 2, z(0)), (-w / 2, z(0))], 0.002, 2), t, RED, edge=0.0014, steps=2)]
    for s in (-1, 1): o.append(box("rail", (s * (w / 2 + 0.0006), -t - 0.0008, z(L - 0.034)), (s * (w / 2 - 0.0058), -0.001, z(0.034)), "metal-aluminum-satin", bevel=0.0010))
    for a, h in ((0.052, 0.024), (0.115, 0.036), (0.178, 0.024)):
        o.append(box("window", (-0.0125, -t - 0.0012, z(a + h / 2)), (0.0125, -t + 0.002, z(a - h / 2)), "plastic-white", bevel=0.0010)); o.append(box("dark", (-0.0095, -t - 0.0014, z(a + h / 2 - 0.003)), (0.0095, -t - 0.0010, z(a - h / 2 + 0.003)), M, bevel=0)); o += vial(0, z(a), h - 0.008 if h > 0.03 else 0.0165, -t - 0.0008, upright=h > 0.03)
    o.append(flat([(0.0035 * math.cos(a), 0.0035 * math.sin(a)) for a in (2 * math.pi * k / 12 for k in range(12))], 0.0004, "rubber-black", y=-t + 0.0001, edge=0)); return o


def hammer():
    o = [loft("handle", [[(a, -0.013 + b, z) for a, b in rect(w, t, min(w, t) * 0.46, 3)] for z, w, t in ((0.002, 0.014, 0.018), (-0.020, 0.013, 0.017), (-0.045, 0.0125, 0.017), (-0.060, 0.017, 0.022), (-0.075, 0.0185, 0.023), (-0.110, 0.0175, 0.022), (-0.135, 0.0195, 0.024), (-0.144, 0.0185, 0.023), (-0.147, 0.013, 0.017))], M, angle=50)]; world_uv(o[0])
    head = [(0.0095, 0), (0.0115, 0.0015), (0.0115, 0.010), (0.0085, 0.013), (0.0085, 0.022), (0.0105, 0.026), (0.0105, 0.044), (0.0082, 0.048), (0.0082, 0.058)]; o.append(place(turned("head", [(0, 0)] + head + [(0, 0.058)], "metal-black-powder", segments=24), (-0.038, -0.0125, 0.008), (1, 0, 0)))
    o.append(place(turned("cap", [(0.0086, 0), (0.0118, 0.001), (0.0124, 0.004), (0.0124, 0.021), (0.0110, 0.0245), (0.0070, 0.026), (0, 0.0262)], RED, segments=24), (0.0195, -0.0125, 0.008), (1, 0, 0))); return o


def scissors():
    o = []; z = -0.108
    for s in (-1, 1):
        big = 1.0 if s < 0 else 0.88; cx, cz = s * 0.0245, -0.040; loop = [(cx + 0.0190 * big * math.cos(a) + s * 0.004 * math.sin(a), -0.0065 + s * 0.0015, cz + 0.0310 * big * math.sin(a)) for a in (2 * math.pi * k / 22 for k in range(22))]; o.append(rod("ring", loop, 0.0046, M, segments=8, closed=True))
        o.append(rod("shank", smooth_line([(cx - s * 0.006, -0.0065 + s * 0.0015, cz - 0.026), (s * 0.0115, -0.0062 + s * 0.0014, -0.084), (s * 0.0045, -0.0058 + s * 0.0012, z + 0.010), (-s * 0.0015, -0.0055 + s * 0.0010, z - 0.004)], 6), [0.0052, 0.0052, 0.0050, 0.0048, 0.0044, 0.0040, 0.0030], M, segments=8))
        pts = [(-0.0070 * s, z + 0.020), (-0.0010 * s, z + 0.022), (0.0062 * s, z + 0.004), (0.0068 * s, z - 0.030), (0.0034 * s, z - 0.090), (-0.0012 * s, z - 0.122), (-0.0026 * s, z - 0.120), (-0.0050 * s, z - 0.060), (-0.0078 * s, z - 0.010)]; o.append(flat(pts, 0.0018, STEEL, y=-0.0046 + s * 0.0010, edge=0.0004))
    o.append(place(lathe("rivet", [(0.0048, 0), (0.0046, 0.0010), (0.0030, 0.0018), (0, 0.0019)], "metal-aluminum-satin", segments=14), (0, -0.0074, z), (0, -1, 0)))
    for p in o: p.data.transform(Matrix.Rotation(math.radians(4), 4, "Y"))
    return o


def flashlight():
    y = -0.028; put = lambda p: [q.data.transform(Matrix.Translation((0, y, 0))) for q in p]; prof = [(0, -0.176), (0.0235, -0.176), (0.0262, -0.1745), (0.0268, -0.171), (0.0268, -0.160)]
    o = [turned("bezel", prof, M, segments=32), turned("lens", [(0, -0.1764), (0.0225, -0.1764)], "glass-frosted-white", segments=24), turned("head", [(0.0268, -0.160), (0.0275, -0.158), (0.0275, -0.146), (0.0262, -0.143), (0.0215, -0.122), (0.0185, -0.118)], YEL, segments=32), turned("grip", [(0.0185, -0.1185), (0.0176, -0.116)] + [(0.0176 + (0.0008 if k % 2 else 0), -0.114 + k * 0.0052) for k in range(14)] + [(0.0172, -0.040), (0.0165, -0.038)], M, segments=28, angle=25), turned("collar", [(0.0165, -0.040), (0.0186, -0.038), (0.0186, -0.030), (0.0170, -0.026), (0.0110, -0.020), (0, -0.019)], YEL, segments=28)]
    o.append(box("switch", (-0.0050, -0.0205, -0.108), (0.0050, -0.0160, -0.090), YEL, bevel=0.002)); put(o)
    pts = smooth_line([(-0.0125, y, -0.026), (-0.0145, y, -0.010), (-0.0105, y, 0.003), (0, y, 0.0085), (0.0105, y, 0.003), (0.0145, y, -0.010), (0.0125, y, -0.026)], 14); o.append(bar("loop", pts, 0.013, 0.0058, YEL, across=(0, 1, 0), r=0.0022, corner=2, ease=0)); return o


def pliers(mat, L=0.13, spread=0.026, nose="cutter", cuffs=None):
    """Jaws up, handles down. spread: how far the handle ends stand from the middle."""
    o = []; coat = lambda q: paint(q, mat) if mat in PALETTE else q; body = PAINTED if mat in PALETTE else mat; j = L * 0.30; t = 0.0085; w = 0.0105 if nose == "cutter" else 0.0085
    for s in (-1, 1):
        jaw = [(0.0003 * s, j * 0.18), (0.0003 * s, j), (0.0024 * s, j + 0.0015), (w * 0.72 * s, j * 0.78), (w * s, j * 0.45), (w * 0.95 * s, j * 0.12), (w * 0.75 * s, -j * 0.12), (w * 0.2 * s, -j * 0.05)] if nose == "cutter" else [(0.0003 * s, j * 0.1), (0.0003 * s, j * 1.25), (0.0020 * s, j * 1.25), (0.0034 * s, j * 0.8), (w * 0.8 * s, j * 0.30), (w * s, j * 0.05), (w * 0.75 * s, -j * 0.15), (w * 0.2 * s, -j * 0.05)]
        o.append(flat(jaw, t, STEEL, y=-0.0022, edge=0.0012, steps=2)); line = smooth_line([(s * 0.0050, -0.0064, -j * 0.02), (s * 0.0072, -0.0066, -j * 0.30), (s * spread * 0.62, -0.0068, -L * 0.27), (s * spread, -0.0068, -L * 0.46), (s * spread * 0.98, -0.0068, -L * 0.60), (s * spread * 0.86, -0.0068, -L * 0.70)], 12)
        o.append(rod("tang", line[:5], 0.0036, STEEL, segments=8)); R = [0.0040, 0.0048, 0.0052, 0.0054, 0.0056, 0.0058, 0.0058, 0.0056, 0.0052, 0.0038]; o.append(coat(rod("handle", line[3:], R, body, segments=10)))
        if cuffs: o.append(rod("cuff", [line[3], Vector(line[3]).lerp(Vector(line[4]), 0.85)], 0.0054, cuffs, segments=10))
    o.append(place(lathe("pivot", [(0.0052, 0), (0.0050, 0.0012), (0.0036, 0.0020), (0, 0.0020)], "metal-aluminum-satin", segments=16), (0, -0.0105, j * 0.08), (0, -1, 0))); return [q for q in o if q]


def screwdriver(color, h=0.075):
    """Standing on its tip."""
    s = turned("driver", [(0, 0.0), (0.0028, 0.0), (0.0028, 0.060), (0.0045, 0.0605), (0.0075, 0.064), (0.0088, 0.070), (0.0070, 0.078), (0.0092, 0.086), (0.0098, 0.060 + h * 0.75), (0.0092, 0.060 + h - 0.006), (0.0060, 0.060 + h), (0, 0.0605 + h)], PAINTED, segments=16); return paint(s, color)
