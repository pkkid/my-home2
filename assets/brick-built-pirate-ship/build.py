"""The pirate ship: a brown hull, white rails, a ram at the bow, a cream sail with a skull in a straw hat, and a striped sail behind it.
The bow looks to -X. The picture on the sail is drawn here, not copied."""
import sys
from bl.common import ROOT
sys.path.insert(0, str(ROOT / "assets/brick-kit"))
from mantelkit import *

W, B, T, R, K = "white", "brown", "dark-tan", "dark-red", "black"


def width(t): return 7 + 39 * math.sin(math.pi / 2 * min(1, t / 0.42)) ** 0.8 - 9 * max(0, (t - 0.6) / 0.4) ** 1.5
def deck(t): return 44 + 16 * max(0, 1 - t / 0.34) ** 0.9 if t < 0.34 else 40 if t < 0.68 else 62
def along(t): return -122 + 250 * t


def oval(cx, cz, rx, rz, n=20, turn=0): c, s = math.cos(turn), math.sin(turn); return [(cx + rx * math.cos(a) * c - rz * math.sin(a) * s, cz + rx * math.cos(a) * s + rz * math.sin(a) * c) for a in (2 * math.pi * q / n for q in range(n))]


def decal(k, fn, shape, color, off):
    """Paints a flat convex shape onto a cloth that is curved from top to bottom."""
    zs = sorted({round(z, 3) for _, z in shape}); lo, hi = zs[0], zs[-1]; zs = sorted(set(zs) | {lo + (hi - lo) * q / 6 for q in range(1, 6)}); zs = [z for i, z in enumerate(zs) if not i or z - zs[i - 1] > 0.02]
    low, high = min(z for _, z in shape), max(z for _, z in shape)
    def cut(z):
        xs = []; z = min(high, max(low, z))
        for a, b in zip(shape, shape[1:] + shape[:1]):
            if min(a[1], b[1]) - 1e-6 <= z <= max(a[1], b[1]) + 1e-6: xs += [a[0], b[0]] if abs(a[1] - b[1]) < 1e-6 else [a[0] + (b[0] - a[0]) * min(1, max(0, (z - a[1]) / (b[1] - a[1])))]
        return min(xs), max(xs)
    for a, b in zip(zs, zs[1:]):
        (l0, r0), (l1, r1) = cut(a + 1e-5), cut(b - 1e-5); q = [Vector(fn(*p, off)) * MM for p in ((l0, a), (r0, a), (r1, b), (l1, b))]; q = [p for i, p in enumerate(q) if (p - q[i - 1]).length > 1e-7]
        if len(q) > 2: k.face(q, color)


def skull(k, fn, x, z, s, color=W, line=K):
    """A skull in a straw hat over crossed bones, s wide."""
    p = lambda pts: [(x + a * s, z + b * s) for a, b in pts]
    for o, c, g in ((0.30, line, 0.022), (0.65, color, 0)):
        for m in (-1, 1):
            d = (m * 0.72, 0.62); n = (-d[1] * 0.092 / 0.95, d[0] * 0.092 / 0.95); n = [q * (1 + g * 11) for q in n]; decal(k, fn, p([(-d[0] + n[0], -d[1] + n[1]), (-d[0] - n[0], -d[1] - n[1]), (d[0] - n[0], d[1] - n[1]), (d[0] + n[0], d[1] + n[1])]), c, o)
            for e in (-1, 1):
                for q in (-1, 1): decal(k, fn, p(oval(e * d[0] + q * 0.085 * d[1], e * d[1] - q * 0.085 * d[0], 0.115 + g, 0.115 + g, 14)), c, o + 0.02)
    for o, c, g in ((1.0, line, 0.026), (1.35, color, 0)): decal(k, fn, p(oval(0, -0.30, 0.25 + g, 0.24 + g)), c, o); decal(k, fn, p(oval(0, 0.02, 0.42 + g, 0.36 + g, 26)), c, o + 0.02)
    for m in (-1, 1): decal(k, fn, p(oval(m * 0.165, 0.0, 0.10, 0.125, 16)), line, 1.8)
    decal(k, fn, p([(-0.05, -0.19), (0.05, -0.19), (0, -0.115)]), line, 1.8); decal(k, fn, p([(-0.19, -0.335), (0.19, -0.335), (0.19, -0.318), (-0.19, -0.318)]), line, 1.8)
    for q in range(5): a = -0.14 + q * 0.07; decal(k, fn, p([(a - 0.008, -0.42), (a + 0.008, -0.42), (a + 0.008, -0.24), (a - 0.008, -0.24)]), line, 1.8)
    for o, c, g in ((2.2, line, 0.022), (2.6, "yellow", 0)): decal(k, fn, p(oval(0, 0.20, 0.64 + g, 0.075 + g, 26)), c, o); decal(k, fn, p([(a, max(b, 0.20)) for a, b in oval(0, 0.24, 0.345 + g, 0.34 + g, 26)]), c, o + 0.02)
    decal(k, fn, p([(-0.342, 0.235), (0.342, 0.235), (0.33, 0.335), (-0.33, 0.335)]), "red", 3.0)


def hull(k):
    ts = [0, 0.07, 0.16, 0.26, 0.34, 0.45, 0.56, 0.68, 0.79, 0.9, 1]
    for s in (-1, 1):
        def side(u, v): t = u if s < 0 else 1 - u; return (along(t) - 13 * (1 - v) * -1 * (1 - t) ** 3 - 6 * v * (1 - t) ** 4, s * width(t) * (0.46 + 0.54 * v ** 0.55), 1.5 + v * (min(deck(t), 58) - 1.5))
        us = ts if s < 0 else [1 - t for t in ts[::-1]]
        k.tiles(side, us, [0, 0.17, 0.34, 0.5, 0.68, 0.84, 1], lambda u, v: "dark-gray" if 0.5 < v < 0.68 and 0.2 < u < 0.8 else "rust" if 0.34 < v < 0.5 else B, thick=4)
        rail = [(along(t) - 6 * (1 - t) ** 4, s * (width(t) - 1.2), min(deck(t), 58)) for t in (0.0, 0.05, 0.11, 0.18, 0.26, 0.34)]
        for a, b in zip(rail, rail[1:]): k.limb((a[0], a[1], a[2] + 15), (b[0], b[1], b[2] + 15), [(0, 5, 3.6), (1, 5, 3.6)], W, 0.6, front=(0, 0, 1)); k.limb((a[0], a[1], a[2] + 0.5), (b[0], b[1], b[2] + 0.5), [(0, 5, 4), (1, 5, 4)], W, 0.6, front=(0, 0, 1))
        for a in rail[1:]: k.box(a[0] - 3, a[0] + 3, a[1] - 1.8, a[1] + 1.8, a[2], a[2] + 14, W)
        for t in (0.34, 0.66):                                 # the white scrolls
            x, y, z = along(t), s * (width(t) + 0.6), 48
            k.rod((x, y - s * 5, z), (x, y + s * 1.6, z), 12, W, 24); [k.rod((x + r * 0.10, y + s * 1.2, z), (x + r * 0.10, y + s * (2.6 + (12 - r) * 0.10), z), r, "gray" if q % 2 else W, 20) for q, r in enumerate((9.4, 7.6, 5.4, 3.6))]
        for t in (0.42, 0.50, 0.58): x = along(t); k.box(x - 9, x + 9, s * width(t) - 2.6, s * width(t) + 2.0, 40, 50, W, 1)
        for q in range(9):                                     # the white rope from the ram to the scroll
            a, b = q / 9, (q + 1) / 9; f = lambda t: (along(0.02 + 0.32 * t) - 5 * (1 - t), s * (width(0.02 + 0.32 * t) + 3.2), 56 - 13 * t - 24 * math.sin(math.pi * t)); k.rod(f(a), f(b), 3.0, W, 10)
        for q in range(5): t = 0.70 + 0.075 * q; x = along(t); k.box(x - 2.4, x + 2.4, s * (width(t) - 1) - 1.8, s * (width(t) - 1) + 1.8, 62, 74, W)
        a, b = along(0.68), along(1); k.box(a, b, s * 36 - 2.4, s * 36 + 2.4, 74, 78, W); k.tiles(lambda u, v: ((a + (b - a) * (u if s < 0 else 1 - u)), s * (width(0.68 + 0.32 * (u if s < 0 else 1 - u)) + 0.4), 44 + 18 * v), 4, 1, W, thick=3)
        for x in (along(0.80), along(0.93)): k.rod((x, s * 34, 51), (x, s * (width(0.86) + 1.6), 51), 5, "yellow", 14)
    out = [(along(t), -width(t) + 2) for t in ts[:5]] + [(along(t), width(t) - 2) for t in ts[:5][::-1]]; k.slab([(x, y) for x, y in out], 44, 52, T, 0.4)
    out = [(along(t), -width(t) + 2) for t in ts[4:8]] + [(along(t), width(t) - 2) for t in ts[4:8][::-1]]; k.slab(out, 32, 38, T, 0.4)
    for q in range(7): x = along(0.36) + q * 11; k.box(x, x + 10.4, -34, 34, 38, 39.6, T if q % 2 else "tan", 0.3)
    k.box(along(0.70), along(0.99), -33, 33, 10, 60, B); k.box(along(0.68), along(0.70), -32, 32, 38, 61, W); k.box(along(0.675), along(0.69), -8, 8, 38, 58, B); k.box(along(0.68), along(1), -36, 36, 60, 63, T); k.box(along(0.985), along(1.0), -35, 35, 14, 62, B)
    for y in (-18, 0, 18): k.box(along(1) - 0.5, along(1) + 1.6, y - 6, y + 6, 40, 54, W); k.box(along(1) + 1, along(1) + 2.2, y - 4, y + 4, 42, 52, "light-blue", 0.2)
    k.box(along(0.985), along(1.005), -36, 36, 74, 78, W); k.box(along(0.10), along(0.90), -16, 16, 0, 12, B)
    for x, y in ((104, -20), (112, 8), (100, 24)): k.rod((x, y, 63), (x, y, 70), 1.8, B, 8); [k.rod((x + 5 * math.cos(q * 2.1), y + 5 * math.sin(q * 2.1), 70 + q * 2.2), (x + 5 * math.cos(q * 2.1), y + 5 * math.sin(q * 2.1), 77 + q * 2.2), 5, "green", 10) for q in range(4)]; k.rod((x - 6, y - 4, 78), (x - 6, y - 4, 82), 2.6, "orange", 10)


def ram(k):
    """The white sheep at the bow."""
    k.limb((-120, 0, 44), (-136, 0, 72), [(0, 18, 20), (0.6, 16, 18), (1, 14, 16)], W, 4, front=(-1, 0, 0)); k.limb((-128, 0, 74), (-160, 0, 64), [(0, 22, 20), (0.3, 24, 23), (0.62, 17, 17), (0.9, 14, 13), (1, 10, 9)], W, 4, front=(0, 0, -1))
    for s in (-1, 1):
        for q, (r, h) in enumerate(((11, 5), (8.4, 6.4), (6, 7.6), (3.4, 8.8))): k.rod((-134 + q * 0.6, s * 10, 76), (-134 + q * 0.6, s * (12 + h), 76), r, "gray" if q % 2 else W, 20)
        k.rod((-147, s * 8.4, 74), (-147, s * 10, 74), 2.2, K, 10); k.limb((-129, s * 11, 66), (-126, s * 22, 60), [(0, 5, 6), (1, 2, 3)], W, 0.6)
    k.person(-133, 0, 88.5, -90, shirt="red", legs="blue", hat="yellow", band="red", sit=True)


def flag(k, x, z, s):
    fn = lambda a, b, o=0: (x + 3 + (a + 17), 2.6 * math.sin((a + 17) / 34 * 5) * -1 - o * 0.5, z + b)
    for q in range(6): a, b = -17 + q * 34 / 6, -17 + (q + 1) * 34 / 6; f = [fn(a, -11), fn(b, -11), fn(b, 11), fn(a, 11)]; k.hull([[(p[0], p[1] + 1.2, p[2]) for p in f], f], K)
    g = lambda a, b, o=0: (x + 3 + a + 17, -3.1 - o * 0.35, z + b); skull(k, g, 0, -0.5, s)


def build():
    k = Kit(); k.M = Matrix.Scale(1.15, 4); hull(k); ram(k)
    # the main mast: crow's nest, flag, and the big sail, blown to the bow
    X = -18; k.rod((X, 0, 36), (X, 0, 206), 4.6, B, 14); k.turn([(0, 0)], B) if False else None
    with k.at(X, 0, 204): k.turn([(9, 0), (16, 15), (14.4, 15), (8, 2), (0, 2)], B, 20); k.turn([(0, 0), (9, 0)], B, 20)
    k.rod((X, 0, 204), (X, 0, 262), 3, K, 12); k.rod((X, 0, 252), (X, 0, 268), 3.8, B, 12); flag(k, X, 252, 13)
    fn = lambda a, b, o=0: (X - 9 - 26 * math.sin(math.pi * (0.08 + 0.80 * (190 - b) / 122)) - o * 0.55, -a * (1 + 0.10 * (190 - b) / 122), b)
    zs = [68 + 122 * q / 10 for q in range(11)]
    for a, b in zip(zs, zs[1:]):
        f = [Vector(fn(*p)) for p in ((-60, a), (60, a), (60, b), (-60, b))]; k.hull([[p + Vector((1.4, 0, 0)) for p in f], f], "cream")
    for y in (-38, 38): decal(k, fn, [(y - 0.5, 69), (y + 0.5, 69), (y + 0.5, 189), (y - 0.5, 189)], "tan", 0.15)
    skull(k, fn, 0, 126, 50)
    k.rod((X - 13, -70, 192), (X - 13, 70, 192), 3, B, 12); k.box(X - 14, X + 2, -4, 4, 188, 196, B); k.rod((X - 22, -66, 69), (X - 22, 66, 69), 1.8, B, 10)
    for s in (-1, 1): [k.rod((X, s * 3, 200), (X + d, s * 40, 46), 0.9, "rust", 6) for d in (-12, 6, 24)]
    # the mast behind it with its slanted, striped sail
    X = 72; k.rod((X, 0, 60), (X, 0, 186), 4, B, 14); k.box(X - 9, X + 9, -9, 9, 168, 172, "rust"); [k.box(X + p * 8 - 1.4, X + p * 8 + 1.4, q * 8 - 1.4, q * 8 + 1.4, 172, 178, "rust") for p in (-1, 1) for q in (-1, 1)]; k.rod((X, 0, 184), (X, 0, 214), 2.2, K, 10); flag(k, X, 201, 11)
    a, b, c = Vector((X - 56, 0, 88)), Vector((X + 50, 0, 206)), Vector((X + 58, 0, 98)); k.rod(tuple(a - (b - a) * 0.04 + Vector((0, 5, 0))), tuple(b + (b - a) * 0.04 + Vector((0, 5, 0))), 2.4, B, 10)
    for q in range(9):                                         # stripes from the yard down to the lower edge
        def f(t): p = a + (b - a) * t; q_ = a + (c - a) * t; return [p + (q_ - p) * v + Vector((0, 11 * math.sin(math.pi * v * 0.9) * math.sin(math.pi * min(1, t + 0.12)) + 5, 0)) for v in (0, 0.25, 0.5, 0.75, 1)]
        L, M = f(q / 9), f((q + 1) / 9)
        for i in range(4): o = [p for j, p in enumerate((L[i + 1], M[i + 1], M[i], L[i]))]; o = o if q else [L[0], M[i + 1], M[i]]; k.hull([[p + Vector((0, 1.2, 0)) for p in o], o], "dark-red" if q % 2 else "cream")
    for s in (-1, 1): [k.rod((X, s * 3, 166), (X + d, s * 34, 66), 0.9, "rust", 6) for d in (-10, 14)]
    k.person(-82, -12, 52, -60, shirt="brown", legs="ink", hat=None, hair="coral", skin="skin-dark"); k.person(-66, 10, 52, -110, shirt="white", legs="dark-green", hair="green"); k.person(84, -6, 63, -30, shirt="white", legs="blue", hair="orange"); k.box(-58, -44, -22, -8, 52, 64, "rust")
    k.box(10, 24, -12, 8, 39, 41, B); k.rod((16, 18, 39), (16, 18, 51), 6, B, 14)
    center([k.done()])
