"""Cloth flowers for vases: full peonies, five-petaled blossom, buds, and cut leaves on wired stems."""
import sys
from bl.common import *
from potted import *

BROAD = curve_of([(0, 0.22), (0.20, 0.62), (0.55, 1.0), (0.80, 0.96), (0.93, 0.66), (1, 0.30)])
ROUND = curve_of([(0, 0.20), (0.30, 0.80), (0.62, 1.0), (0.86, 0.78), (0.96, 0.42), (1, 0.18)])


def axes(axis): a = Vector(axis).normalized(); x = a.orthogonal().normalized(); return a, x, a.cross(x)


def petal(G, at, forward, up, L, W, cell, seed, cols=4, rows=3, cup=0.35, bend=0.6, start=0.0, ruffle=0.0, neck=0.30, dome=0.30, thick=0.0005):
    """A cloth petal with a round, slightly wavy edge. cup: how far its sides rise, bend: how far it curls back toward its tip (negative: over the heart), in radians."""
    r = random.Random(seed); f = Vector(forward).normalized(); s_ = f.cross(Vector(up)).normalized(); u = s_.cross(f); at = Vector(at); cx, cy = cell % 2, cell % 4 // 2; ph = r.uniform(0, 6.28); grid = []; uvs = []; k = 18
    cy_, cz_ = [0.0], [0.0]; an = start
    for i in range(k): an += bend / k * (0.5 + i / k); cy_.append(cy_[-1] + math.cos(an) / k); cz_.append(cz_[-1] - math.sin(an) / k)
    for j in range(rows + 1):
        v = j / rows; w = W / 2 * (neck + (1 - neck) * math.sin(math.pi / 2 * min(1, v * 1.35)) ** 0.9) * (1 - 0.10 * max(0, v - 0.7) / 0.3); row = []; uv = []
        for i in range(cols + 1):
            s = -1 + 2 * i / cols; q = v * (1 - dome * s * s * v); e = min(q * k, k - 1e-6); m = int(e); y = cy_[m] + (cy_[m + 1] - cy_[m]) * (e - m); z = cz_[m] + (cz_[m + 1] - cz_[m]) * (e - m); x = s * w * (1 - 0.10 * cup); h = cup * w * s * s * (0.4 + 0.6 * v) + ruffle * W * v * v * math.sin(3.4 * s + ph) * (0.35 + 0.65 * abs(s))
            row.append(at + s_ * x + f * (y * L) + u * (z * L + h)); uv.append(((cx + 0.5 + 0.47 * s * w / (W / 2)) / 2, (cy + 0.02 + 0.95 * q) / 2))
        grid.append(row); uvs.append(uv)
    for sign in (1, -1):
        b0 = len(G.V); n = cols + 1
        for j, row in enumerate(grid):
            for i, p in enumerate(row): a = grid[min(j + 1, rows)][i] - grid[max(j - 1, 0)][i]; c = row[min(i + 1, cols)] - row[max(i - 1, 0)]; nn = c.cross(a).normalized(); G.V.append(p + nn * (sign * thick / 2 * (0.15 if i in (0, cols) or j == rows else 1)))
        for j in range(rows):
            for i in range(cols): q = [(j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)]; q = q if sign > 0 else q[::-1]; G.F.append([b0 + a * n + c for a, c in q]); G.T.append([uvs[a][c] for a, c in q])


def peony(P, at, axis, R, cell, seed, n=30, open_=1.0):
    """Cupped petals in a spiral: wide ones outside that lie almost flat, narrow crumpled ones that close over the heart. cell: which color of the picture."""
    r = random.Random(seed); a, x, y = axes(axis); at = Vector(at)
    for i in range(n):
        t = (i / (n - 1)) ** 0.80; w = i * GOLD + r.uniform(-0.22, 0.22); out = x * math.cos(w) + y * math.sin(w); el = 1.50 - 1.28 * open_ * t + r.uniform(-0.12, 0.12); L = R * (0.52 + 0.52 * t) * r.uniform(0.88, 1.08); f = out * math.cos(el) + a * math.sin(el); up = a * math.cos(el) - out * math.sin(el)
        petal(P, at + out * (0.0015 + 0.010 * t) + a * (0.009 * (1 - t)), f, up, L, L * (0.78 + 0.34 * t) * r.uniform(0.92, 1.10), cell, r.randrange(9999), *((3, 2) if t < 0.42 else (6, 3)), cup=0.62 - 0.25 * t, bend=-1.25 * (1 - t) + 0.75 * t, ruffle=0.045 + 0.03 * t, dome=0.24, thick=0.0006)


def blossom(P, C, at, axis, R, seed, n=5, cells=4):
    """Five round petals that overlap around a small yellow heart."""
    r = random.Random(seed); a, x, y = axes(axis); at = Vector(at); w0 = r.uniform(0, 6.28); lift = r.uniform(0.15, 0.60)
    for i in range(n):
        w = w0 + i * 2 * math.pi / n + r.uniform(-0.10, 0.10); out = x * math.cos(w) + y * math.sin(w); f = out * math.cos(lift) + a * math.sin(lift); up = a * math.cos(lift) - out * math.sin(lift)
        petal(P, at + out * 0.0006 + a * 0.0005 * (i % 2), f, up, R * r.uniform(0.92, 1.08), R * r.uniform(1.00, 1.18), r.randrange(cells), r.randrange(9999), 2, 2, cup=0.30, bend=0.55, ruffle=0.05, neck=0.34, dome=0.34, thick=0.0004)
    if C: C.stalk([at + a * R * 0.02, at + a * R * 0.26], R * 0.11, R * 0.13, 5, 1)


def bud(P, at, axis, L, seed, n=4, cell=None):
    """Petals still closed around each other."""
    r = random.Random(seed); a, x, y = axes(axis)
    for i in range(n): w = i * 2 * math.pi / n + seed; out = x * math.cos(w) + y * math.sin(w); petal(P, Vector(at) + out * L * 0.06, a + out * 0.75, a * 0.75 - out, L, L * 0.86, r.randrange(4) if cell is None else cell, r.randrange(9999), 2, 3, cup=0.65, bend=-1.55, neck=0.4, dome=0.35, thick=0.0005)


def spray(F, S, base, tip, n, L, W, seed, outline=OVAL, clear=()):
    """A stem with leaves on both sides and one at its end. clear: (middle, radius) of flowers that no leaf may grow through."""
    r = random.Random(seed); base, tip = Vector(base), Vector(tip); mid = base.lerp(tip, 0.55) + UP * (tip - base).length * 0.12; end, d = S.stalk([base, mid, tip], 0.0016, 0.0010, 5, 6); side = d.cross(UP).normalized()
    for i in range(n):
        t = 1 if i == n - 1 else 0.42 + 0.50 * i / max(1, n - 1); p = (base.lerp(mid, t)).lerp(mid.lerp(tip, t), t); s = 0 if i == n - 1 else (1 if i % 2 else -1); l = L * r.uniform(0.82, 1.1); go = d + side * s * r.uniform(0.7, 1.1) + UP * r.uniform(-0.1, 0.3)
        if any((p + go.normalized() * l * q - c).length < R for c, R in clear for q in (0.2, 0.6, 1.0)): continue
        F.leaf(p, go, UP + d * 0.15 + side * r.uniform(-0.3, 0.3), l, l * W, outline, r.randrange(999), nx=2, ny=4, fold=0.16, droop=r.uniform(0.3, 0.9), wave=0.02, thick=0.0006, follow=True)
