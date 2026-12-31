"""Chandelier over the stairs: a square black column in nickel caps, four flat arms with curved braces, black candle blocks with a ring, and square cream shades, on a chain. Ceiling at z=0. Arms point along x and y."""
from bl.common import *
from hallkit import *


NICKEL, BLACK, R = "metal-nickel-brushed", "wood-ebony", 0.255


def square(name, sections, mat, at=(0, 0), r=0.0010, corner=2):
    """A stack of square plates and flares. sections: (z, half width), from bottom to top."""
    o = prism(name, [(z, w, w, min(r, w * 0.4)) for z, w in sections], mat, corner=corner, angle=32); o.data.transform(Matrix.Translation((*at, 0))); return o


def finial(at, z, s=1.0):
    o = turned("finial", [(0.0, -0.0340), (0.0030, -0.0330), (0.0046, -0.0300), (0.0036, -0.0262), (0.0030, -0.0245), (0.0062, -0.0215), (0.0086, -0.0170), (0.0082, -0.0125), (0.0050, -0.0090), (0.0046, -0.0070), (0.0100, -0.0045), (0.0104, -0.0020), (0.0104, 0.0005)], NICKEL, segments=20); o.data.transform(Matrix.Translation((*at, z)) @ Matrix.Scale(s, 4)); return o


def link(z, k, w=0.0100, h=0.0185, r=0.00165):
    """One long chain link; every other one is turned."""
    pts = [(w * math.cos(a), (h - w) * (1 if math.sin(a) >= 0 else -1) + w * math.sin(a)) for a in (math.pi * (i + 0.5) / 6 for i in range(12))]; o = rod("link", [(x, 0, b) for x, b in pts], r, NICKEL, segments=6, role="shell", closed=True); o.data.transform(Matrix.Translation((0, 0, z)) @ Matrix.Rotation(math.pi / 2 * (k % 2) + 0.3, 4, "Z")); return o


def shade(at):
    """Four slightly bowed cloth sides on a wire frame, open above and below, with a narrow trim."""
    lo, hi, h = 0.105, 0.060, 0.160; z0 = -0.820; N = 5; rows = []; m = 6
    for i in range(m + 1):
        t = i / m; w = lo + (hi - lo) * t; ring = outline(w, w, 0.0050, 3); rows.append([(x + at[0], y + at[1], z0 + h * t) for x, y in ring])
    o = sheet("shade", rows, "fabric-shade-cream", thick=0.0011, wrap=True, angle=40); out = [o]
    for z, w in ((z0 + 0.0002, lo), (z0 + h - 0.0070, hi + (lo - hi) * 0.0070 / h)):
        k = (lo - hi) / h; out.append(sheet("trim", [[(x + at[0], y + at[1], z + d) for x, y in outline(w - k * d + 0.0007, w - k * d + 0.0007, 0.0054, 3)] for d in (0.0, 0.0068)], "fabric-shade-cream", thick=0.0007, wrap=True, angle=40))
    z = z0 + h - 0.028; w = hi + (lo - hi) * 0.028 / h - 0.002                 # the spider: a cross that sits on the candle
    for a, b in (((-w, 0), (w, 0)), ((0, -w), (0, w))): out.append(rod("wire", [(at[0] + a[0], at[1] + a[1], z), (at[0] + b[0], at[1] + b[1], z)], 0.0010, NICKEL, segments=5, role="shell"))
    return out


def build():
    parts = [turned("canopy", [(0.0, -0.0400), (0.0100, -0.0400), (0.0130, -0.0370), (0.0140, -0.0300), (0.0300, -0.0270), (0.0520, -0.0190), (0.0600, -0.0110), (0.0640, -0.0060), (0.0650, -0.0010), (0.0650, 0.0)], NICKEL, segments=48)]
    loop = lambda z, k, w=0.0115: rod("loop", [(w * math.cos(a) * math.cos(k), w * math.cos(a) * math.sin(k), z + w * math.sin(a)) for a in (2 * math.pi * i / 16 for i in range(16))], 0.0021, NICKEL, segments=6, role="shell", closed=True); parts.append(loop(-0.0490, 0.3)); top, low = -0.0700, -0.4380; n = 13; pitch = (top - low) / (n - 1)
    for k in range(n): parts.append(link(top - k * pitch, k + 1))
    f = [(-0.017, -0.5080), (-0.017, -0.4480), (0.017, -0.4480), (0.017, -0.5080)]; parts.append(rod("frame", [Vector((x, 0, z)) for x, z in f], 0.0032, NICKEL, segments=8, role="shell")); [setattr(parts[-1], "rotation_euler", (0, 0, 0.3))]
    parts[-1].data.transform(Matrix.Rotation(0.3, 4, "Z")); parts[-1].rotation_euler = (0, 0, 0)
    parts.append(square("cap", [(-0.5600, 0.0250), (-0.5530, 0.0250), (-0.5510, 0.0300), (-0.5450, 0.0320), (-0.5330, 0.0440), (-0.5290, 0.0520), (-0.5270, 0.0550), (-0.5215, 0.0550), (-0.5200, 0.0535), (-0.5180, 0.0330), (-0.5110, 0.0300), (-0.5085, 0.0210), (-0.5070, 0.0200)], NICKEL)); column = square("column", [(-0.9300, 0.0215), (-0.9295, 0.0225), (-0.5535, 0.0225), (-0.5530, 0.0215)], BLACK); grain(column, "z", 3); parts.append(column)
    parts += [square("foot", [(-0.9900, 0.0090), (-0.9870, 0.0110), (-0.9790, 0.0340), (-0.9760, 0.0500), (-0.9750, 0.0525), (-0.9700, 0.0525), (-0.9685, 0.0510), (-0.9660, 0.0360), (-0.9560, 0.0300), (-0.9500, 0.0260), (-0.9290, 0.0260), (-0.9275, 0.0250)], NICKEL), finial((0, 0), -0.9880, 0.95)]
    for i in range(4):
        a = math.pi / 2 * i; d = Vector((math.cos(a), math.sin(a), 0)); t = Vector((-d.y, d.x, 0)); at = (d * R).xy; V = lambda r, z: d * r + Vector((0, 0, z)); new = []
        new.append(ribbon("arm", [V(0.0240, -0.9380), V(0.12, -0.9380), V(R - 0.0230, -0.9380)], 0.0200, 0.0070, NICKEL, up=t, bevel=0.0012))
        pts = [V(0.0252, -0.5620), V(0.0262, -0.6000), V(0.0275, -0.6500), V(0.0310, -0.7000), V(0.0400, -0.7500), V(0.0560, -0.7980), V(0.0800, -0.8400), V(0.1120, -0.8740), V(0.1500, -0.8980), V(0.1900, -0.9110), V(0.2320, -0.9150)]; fine = []
        for k in range(len(pts) - 1):
            p0, p1, p2, p3 = pts[max(k - 1, 0)], pts[k], pts[k + 1], pts[min(k + 2, len(pts) - 1)]; fine += [0.5 * (2 * p1 + (p2 - p0) * s + (2 * p0 - 5 * p1 + 4 * p2 - p3) * s * s + (3 * p1 - p0 - 3 * p2 + p3) * s ** 3) for s in (0, 0.5)]
        for s in (-1, 1): new.append(ribbon("brace", [p + t * 0.0068 * s for p in fine + [pts[-1]]], 0.0068, 0.0058, NICKEL, up=t, bevel=0.0012))
        block = square("block", [(-0.9480, 0.0240), (-0.9475, 0.0250), (-0.8835, 0.0250), (-0.8830, 0.0240)], BLACK, at); grain(block, "z", 10 + i); new.append(block)
        new.append(square("base", [(-0.9640, 0.0090), (-0.9620, 0.0110), (-0.9570, 0.0250), (-0.9545, 0.0340), (-0.9535, 0.0350), (-0.9495, 0.0350), (-0.9480, 0.0330), (-0.9470, 0.0270)], NICKEL, at)); new.append(finial(at, -0.9625, 0.72))
        new.append(square("cup", [(-0.8840, 0.0270), (-0.8810, 0.0285), (-0.8780, 0.0290), (-0.8680, 0.0370), (-0.8650, 0.0415), (-0.8635, 0.0425), (-0.8590, 0.0425), (-0.8575, 0.0410), (-0.8560, 0.0200), (-0.8520, 0.0170), (-0.8515, 0.0160)], NICKEL, at))
        c = turned("candle", [(0.0118, -0.8560), (0.0120, -0.8000), (0.0112, -0.7985), (0.0, -0.7985)], "plastic-ivory-gloss", segments=20); c.data.transform(Matrix.Translation((*at, 0))); new.append(c); g, cap = bulb(f"bulb-{i + 1}", (*at, -0.7860), (0, 0, 1), 0.92, 20, "candle"); new.append(cap)
        o = V(R + 0.0275, -0.9130); q = 0.0118; new.append(rod("ring", [o + d * 0.0012 + t * q * math.cos(b) + Vector((0, 0, q * math.sin(b) - q * 0.6)) for b in (2 * math.pi * k / 20 for k in range(20))], 0.0018, NICKEL, segments=6, role="shell", closed=True)); new.append(place(lathe("post", [(0.0040, -0.003), (0.0040, 0.0012), (0.0026, 0.0026), (0.0026, 0.0052), (0.0, 0.0056)], NICKEL, segments=12), V(R + 0.0250, -0.9085), d))
        parts += new; fuse(f"shade-{i + 1}", shade(at))
    fuse("chandelier", parts)
