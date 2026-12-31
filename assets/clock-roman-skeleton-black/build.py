"""Black openwork wall clock: a thin rim, a ring, Roman numerals of slim bars between them with their tops outward, four pairs of small scrolls around a matte disc, and tapered silver hands. Faces -Y; the hands rest at 12. No maker's mark."""
from bl.common import *
from porchkit import *

R = C = 0.155; BLACK, HAND = "metal-black-powder", "metal-aluminum-satin"; NUMERALS = ["XII", "I", "II", "III", "IIII", "V", "VI", "VII", "VIII", "IX", "X", "XI"]


def ring(name, prof, seg=96, angle=30): o = turned(name, prof, BLACK, segments=seg, angle=angle); return place(o, (0, 0, 0), (0, -1, 0))


def strip(a, b, wide, y0=-0.0040, y1=-0.0016):
    """A flat bar between two points of the face, seen from the front (x, z)."""
    a, b = Vector(a), Vector(b); d = (b - a).normalized(); n = Vector((-d.y, d.x)) * wide / 2; return extrude("bar", [tuple(a - n), tuple(b - n), tuple(b + n), tuple(a + n)], y1 - y0, BLACK, axis="y", at=y0, bevel=0.0004, segments=1)


def hand(name, long, wide, y):
    """Flat, tapered to the tip, with a short tail and a ridge along the middle."""
    rows = [(-long * 0.24, wide * 0.36), (-long * 0.10, wide * 0.50), (0.0, wide * 0.60), (long * 0.12, wide * 0.50), (long * 0.60, wide * 0.32), (long * 0.985, wide * 0.10), (long, 0.0004)]; bm = bmesh.new(); T = [[bm.verts.new((s * w, y - (0.0006 if s == 0 else 0.0002), z)) for s in (-1, 0, 1)] for z, w in rows]; B = [[bm.verts.new((s * w, y + 0.0002, z)) for s in (-1, 1)] for z, w in rows]
    for a, b, c, d in zip(T, T[1:], B, B[1:]):
        for f in ((a[0], a[1], b[1], b[0]), (a[1], a[2], b[2], b[1]), (c[1], c[0], d[0], d[1]), (a[0], b[0], d[0], c[0]), (b[2], a[2], c[1], d[1])): bm.faces.new(f)
    for l, b in ((T[0], B[0]), (T[-1], B[-1])): bm.faces.new((l[0], l[1], l[2], b[1], b[0]))
    o = finish(name, bm, HAND, "dynamic", 15, hard=False); world_uv(o); hub = turned("hub", [(0.0052, -0.0003), (0.0052, 0.0006), (0.0044, 0.0010), (0, 0.0010)], HAND, 24, role="dynamic"); o = fuse(name, [o, place(hub, (0, y, 0), (0, -1, 0))]); o["role"] = "dynamic"; o.location = (0, 0, C); return o


def build():
    y = 0.0095; p = [ring("rim", [(0.1450, -0.0085), (0.1450, 0.0088), (0.1458, 0.0100), (0.1540, 0.0100), (0.1550, 0.0088), (0.1550, -0.0085), (0.1540, -0.0095), (0.1458, -0.0095), (0.1450, -0.0085)]), ring("inner", [(0.1020, 0.0014), (0.1020, 0.0040), (0.1024, 0.0045), (0.1051, 0.0045), (0.1055, 0.0040), (0.1055, 0.0014), (0.1020, 0.0014)], 80), ring("disc", [(0, -0.0020), (0.0750, -0.0020), (0.0755, -0.0012), (0.0755, 0.0024), (0.0748, 0.0030), (0, 0.0030)], 72)]
    lo, hi = 0.1045, 0.1458; bars = []
    for h, text in enumerate(NUMERALS):
        a = 2 * math.pi * h / 12; out, side = Vector((math.sin(a), math.cos(a))), Vector((math.cos(a), -math.sin(a))); wide = {"I": 0.0085, "V": 0.0175, "X": 0.0180}; total = sum(wide[c] for c in text); x = -total / 2
        at = lambda u, r: side * (u * (0.84 + 0.16 * (r - lo) / (hi - lo))) + out * r
        def line(u0, u1, w=0.0031, lift=0.0): bars.append(strip(at(u0, lo), at(u1, hi), w, -0.0040 - lift, -0.0016 - lift))
        for c in text:
            m = x + wide[c] / 2
            if c == "I" and len(text) == 1: line(m - 0.0030, m - 0.0030); line(m + 0.0030, m + 0.0030)
            elif c == "I": line(m, m, 0.0040)
            if c == "V": line(m - 0.0022, m - 0.0085); line(m + 0.0008, m - 0.0040); line(m + 0.0012, m + 0.0070, 0.0022, 0.0002)
            if c == "X": line(m + 0.0055, m - 0.0085); line(m + 0.0090, m - 0.0045); line(m - 0.0078, m + 0.0072, 0.0022, 0.0002)
            x += wide[c]
    # scrolls: in each corner two wires cross and end in curls that touch the disc and the ring
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2; out, side = Vector((math.sin(a), 0, math.cos(a))), Vector((math.cos(a), 0, -math.sin(a)))
        for s in (-1, 1):
            c0 = (s * 0.0300, 0.0840); pts = [(-s * 0.0150, 0.1015), (-s * 0.0060, 0.0940), (s * 0.0060, 0.0850), (s * 0.0150, 0.0785)]
            for j in range(19): t = j / 18; q = math.radians(-120 + 480 * t); r = 0.0105 * (1 - 0.72 * t); pts.append((c0[0] + s * r * math.cos(q) * 1.0, c0[1] + r * math.sin(q) - 0.0005))
            P = [side * u + out * (v - u * u * 3.2) + Vector((0, -0.0028 - 0.0004 * s, 0)) for u, v in pts]; bars.append(rod("scroll", bend(P, 2), 0.00150, BLACK, 6, role="shell"))
            P = [side * u + out * (v - u * u * 3.2) + Vector((0, -0.0028, 0)) for u, v in ((s * 0.0010, 0.0760), (s * 0.0060, 0.0835), (s * 0.0135, 0.0925), (s * 0.0215, 0.1030))]; bars.append(rod("scroll", bend(P, 4), 0.00130, BLACK, 6, role="shell"))
    for o in p + bars: o.data.transform(Matrix.Translation((0, 0, C)))
    p.append(place(turned("motor", [(0.0280, 0.0015), (0.0280, 0.0092), (0, 0.0092)], "plastic-black-matte", 24), (0, 0, C), (0, 1, 0))); pin = place(turned("pin", [(0.0022, 0.0025), (0.0022, 0.0078), (0.0016, 0.0084), (0, 0.0084)], "metal-brass-satin", 16), (0, 0, C), (0, -1, 0)); fuse("clock", p + bars + [pin])
    hand("hand-hour", 0.070, 0.0098, -0.0044); hand("hand-minute", 0.100, 0.0084, -0.0062)
