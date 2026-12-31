#!/usr/bin/env -S uv run --quiet --with numpy --with scipy --with skia-python --with pillow python
"""Draws every leaf, needle spray, and flower of the garden plants into one picture with an outline.

    materials/leaves-garden/make.py [only,these,cells]     writes leaves.png and cells.json (given names: only those are drawn again)

Everything is drawn by this program, nothing is photographed or copied. Colors are true leaf colors without light or
shadow. A cell stands with its stalk at the bottom, in the middle. pipeline/grow_shrubs.py reads cells.json.
"""
import json, math, pathlib, sys
import numpy as np, skia
from scipy import ndimage as nd

HERE = pathlib.Path(__file__).parent; SS = 2; CELLS = {}
rgb = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])


class Cell:
    """One picture. Coordinates: x across from the middle, y up from the stalk, 1 = the height of the cell."""
    def __init__(s, name, w, h, seed=0):
        s.name, s.w, s.h = name, w, h; s.W, s.H = w * SS, h * SS; s.rng = np.random.default_rng(seed + sum(map(ord, name)))
        s.a = np.zeros((s.H, s.W)); s.c = np.zeros((s.H, s.W, 3)); s.pad = 6 / h; CELLS[name] = s

    def xy(s, p): p = np.asarray(p, float).reshape(-1, 2); return np.stack([s.W / 2 + p[:, 0] * s.H, s.H - p[:, 1] * s.H], 1)

    def mask(s, draw):
        """Runs draw(canvas, to_pixels) and returns how much of each pixel is covered."""
        buf = np.zeros((s.H, s.W, 4), np.uint8); surf = skia.Surface(buf); draw(surf.getCanvas()); surf.flushAndSubmit() if hasattr(surf, "flushAndSubmit") else None
        return buf[..., 3] / 255.0

    def poly(s, *shapes):
        def go(cv):
            p = skia.Paint(AntiAlias=True, Color=0xFFFFFFFF)
            for q in shapes:
                path = skia.Path(); path.addPoly([skia.Point(*map(float, v)) for v in s.xy(q)], True); path.setFillType(skia.PathFillType.kWinding); cv.drawPath(path, p)
        return s.mask(go)

    def lines(s, strokes):
        """strokes: (points, width at start, width at end), widths in cell heights."""
        return s.poly(*[ribbon(q, a, b) for q, a, b in strokes]) if strokes else np.zeros((s.H, s.W))

    def noise(s, size, seed=0):
        r = np.random.default_rng(seed + sum(map(ord, s.name))); n = nd.gaussian_filter(r.standard_normal((s.H, s.W)), size * SS, mode="wrap"); return n / n.std()

    def over(s, mask, color):
        """Lays color (one, or one per pixel) over what is there."""
        m = mask[..., None]; s.c = s.c * (1 - m) + np.broadcast_to(color, s.c.shape) * m; s.a = s.a + mask * (1 - s.a)


def ribbon(q, a, b):
    q = np.asarray(q, float); t = np.gradient(q, axis=0); t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9); n = np.stack([-t[:, 1], t[:, 0]], 1); w = np.linspace(a, b, len(q))[:, None] / 2
    return np.concatenate([q + n * w, (q - n * w)[::-1]])


def bez(p0, p1, p2, n=14):
    t = np.linspace(0, 1, n)[:, None]; return (1 - t) ** 2 * np.array(p0, float) + 2 * t * (1 - t) * np.array(p1, float) + t * t * np.array(p2, float)


def outline(width, prof, teeth=0, depth=0.1, forward=0.02, y0=0.03, y1=0.985, skew=0.0, wave=0.0, n=700, rng=None):
    """Both sides of a leaf. prof: half widths from stalk to tip, 1 = widest."""
    t = np.linspace(0, 1, n); k = np.linspace(0, 1, len(prof)); from scipy.interpolate import PchipInterpolator
    hw = np.maximum(PchipInterpolator(k, prof)(t), 0) * width / 2; out = []
    for sg in (-1, 1):
        ph = 0.0 if sg < 0 else 0.45; s = (t * teeth + ph) % 1; tooth = np.where(s < 0.82, s / 0.82, (1 - s) / 0.18) if teeth else 0 * t
        x = hw * (1 + depth * (tooth - 0.5)) + wave * width * np.sin(t * 19 + ph * 9) * np.sin(np.pi * t); y = t + forward * tooth * np.sin(np.pi * np.clip(t, 0, 1)) + (skew * sg * 0.06 * (1 - t) ** 2)
        out.append(np.stack([sg * np.maximum(x, 0), y0 + np.clip(y, 0, 1) * (y1 - y0)], 1))
    return np.concatenate([out[0], out[1][::-1]]), lambda y: np.interp((np.asarray(y) - y0) / (y1 - y0), t, hw)


def blade(name, w, h, width, prof, color, vein, pairs=7, angle=50, curve=0.35, reach=0.95, teeth=0, depth=0.1, forward=0.02, mid=0.016, side=0.006, strength=0.55, quilt=0.25, mottle=0.03, tip=None, edge=None, edge_w=0.0,
          parallel=0, net=0.5, skew=0, wave=0, y0=0.03, gradient=None, seed=0, forked=False):
    """A simple leaf: midrib, side veins that bend toward the tip, a fine net between them, and slightly raised skin."""
    s = Cell(name, w, h, seed); pts, hw = outline(width, prof, teeth, depth, forward, y0=y0, skew=skew, wave=wave); m = s.poly(pts); r = s.rng
    main = [([(0, 0), (0, 0.3), (0, 0.6), (0, 0.97)], mid, mid * 0.2)]; sides = []
    if parallel:                                                     # hosta, grasses: veins run from stalk to tip
        for j in range(1, parallel + 1):
            u = j / (parallel + 0.6)
            for sg in (-1, 1): y = np.linspace(y0 + 0.01, 0.985, 40); sides.append((np.stack([sg * hw(y) * u, y], 1), side, side * 0.4))
    for j in range(pairs):
        y = y0 + (0.05 + 0.80 * ((j + 0.3) / max(pairs, 1)) ** 0.92) * (1 - y0)
        for sg in (-1, 1):
            yy = y + sg * 0.008 + r.normal(0, 0.003); a = math.radians(angle * (1 - 0.25 * j / pairs) + r.normal(0, 2)); L = 0.0
            for L in np.linspace(0.02, 0.8, 80):                         # as far as the edge
                end = np.array([sg * L * math.sin(a), yy + L * math.cos(a) + curve * L * L * 1.6]);
                if abs(end[0]) > hw(end[1]) * reach or end[1] > 0.97: break
            q = bez((0, yy), (sg * L * math.sin(a) * 0.62, yy + L * math.cos(a) * 0.5), end); sides.append((q, side, side * 0.35))
            if forked and j < pairs * 0.7:
                for f in (0.45, 0.68): p = q[int(f * 13)]; sides.append((bez(p, p + [sg * 0.03, -0.004], p + [sg * 0.075, 0.012]), side * 0.6, side * 0.2))
    M, S = s.lines(main), s.lines(sides); ridge = np.maximum(M, S * 0.8); soft = nd.gaussian_filter(ridge, 0.012 * s.H); soft /= max(soft.max(), 1e-6)
    cell = nd.gaussian_filter(r.random((s.H, s.W)), 1.1 * SS); cell = np.abs(cell - nd.gaussian_filter(cell, 2.4 * SS)); cell = 1 - np.clip(cell / np.percentile(cell, 60), 0, 1)   # fine net of veins
    y, x = np.mgrid[0:s.H, 0:s.W]; Y = 1 - y / s.H; X = np.abs(x - s.W / 2) / s.H; ed = nd.distance_transform_edt(m > 0.5) / s.H
    c = np.broadcast_to(rgb(color), s.c.shape) * (1 + mottle * s.noise(0.05 * h, 1) + 0.035 * s.noise(1.6, 2) + 0.05 * net * (cell - 0.5))[..., None]
    if tip: c = c + (rgb(tip) - rgb(color)) * np.clip((Y - 0.45) / 0.55, 0, 1)[..., None] ** 1.5
    if gradient: c = c + (rgb(gradient) - rgb(color)) * np.clip(1 - Y / 0.35, 0, 1)[..., None] ** 1.4
    if edge:
        f = np.clip((edge_w * (1 + 0.55 * s.noise(9, 5) * 0.5) - ed) / 0.012 + 0.5, 0, 1)[..., None]; c = c * (1 - f) + rgb(edge) * (1 + 0.02 * s.noise(2, 6))[..., None] * f
    c = c * (1 - quilt * (soft - 0.3) * (1 - ridge))[..., None]; v = (strength * np.maximum(M, S * 0.75))[..., None]; c = c * (1 - v) + rgb(vein) * v
    c = c * (1 + 0.10 * np.exp(-ed / 0.006))[..., None]; s.over(m, np.clip(c, 0, 1)); return s


def lace(name, seed, color, rib, w=520, h=520):
    """Laceleaf Japanese maple: narrow lobes, each cut again into toothed fingers."""
    s = Cell(name, w, h, seed); r = s.rng; base = np.array([0, 0.27]); shapes, ribs = [], [([(0, 0), (0.004, 0.14), tuple(base)], 0.011, 0.009)]
    for a, L in ((0, 0.67), (31, 0.63), (-31, 0.62), (62, 0.49), (-62, 0.50), (95, 0.33), (-95, 0.32), (132, 0.17), (-132, 0.16)):
        a = math.radians(a + r.normal(0, 3)); L *= r.uniform(0.92, 1.06); d = np.array([math.sin(a), math.cos(a)]); side = np.array([d[1], -d[0]]); bow = r.normal(0, 0.05) + 0.05 * np.sign(a)
        t = np.linspace(0, 1, 40); line = base + d * (t * L)[:, None] + side * (bow * L * np.sin(np.pi * t * 0.9))[:, None]
        # The lobe itself is hardly wider than its rib near the hand, and widest at two thirds.
        wide = L * (0.010 + 0.024 * np.exp(-((t - 0.6) / 0.26) ** 2)) * (1 - t ** 5); shapes.append(np.concatenate([line + side * wide[:, None], (line - side * wide[:, None])[::-1]])); ribs.append((line, 0.0075, 0.002))
        n = max(3, round(3 + L * 6))
        for j in range(n):
            u = 0.22 + 0.72 * (j + 0.5) / n
            for sg in (1, -1):
                v = min(u + (0.03 if sg > 0 else 0) + r.normal(0, 0.01), 0.97); p = line[int(v * 39)]; g = math.radians(30 + 10 * (1 - v) + r.normal(0, 4)); f = d * math.cos(g) + side * sg * math.sin(g)
                l = L * 0.27 * (0.35 + 0.65 * math.sin(math.pi * min(1, v * 1.08)) ** 0.8) * r.uniform(0.85, 1.12); nn = np.array([f[1], -f[0]]); tt = np.linspace(0, 1, 26); saw = (tt * 4.3) % 1; hw = l * (0.058 * np.sin(np.pi * np.clip(tt * 0.9 + 0.12, 0, 1)) + 0.030 * saw * (tt < 0.9)) * (1 - tt ** 4)
                q = p + f * (tt * l)[:, None] + d * (0.10 * l * tt ** 2)[:, None]; shapes.append(np.concatenate([q + nn * hw[:, None], (q - nn * hw[:, None])[::-1]])); ribs.append((q[:20], 0.004, 0.0012))
    m = s.poly(*shapes, ribbon(ribs[0][0], 0.011, 0.009)); R = s.lines(ribs); c = rgb(color) * (1 + 0.09 * s.noise(18, 1) + 0.05 * s.noise(2, 2))[..., None]
    y = 1 - np.mgrid[0:s.H, 0:s.W][0] / s.H; c = c * (1 + 0.25 * (y - 0.5))[..., None]; v = (0.7 * R)[..., None]; s.over(m, np.clip(c * (1 - v) + rgb(rib) * v, 0, 1)); return s


def needles(name, w, h, color, twig, count, length, lean, wide=0.012, one_side=True, taper=0.6, seed=0, tipcolor=None, stem=0.03, vary=0.12):
    """A half comb of needles: the shoot stands on the left edge (one_side) or in the middle."""
    s = Cell(name, w, h, seed); r = s.rng; x0 = -w / h / 2 + 0.008 if one_side else 0.0
    s.over(s.lines([([(x0, 0), (x0, 0.45), (x0, 0.9)], stem, stem * 0.6)]), rgb(twig)); todo = []
    for j in range(count):
        u = (j + r.random()) / count
        for sg in ((1,) if one_side else (1, -1)): todo.append((u, sg))
    for u, sg in sorted(todo, key=lambda v: v[0] + r.normal(0, 0.12)):
        a = math.radians(r.normal(lean, 9) * (1 - 0.55 * u ** 2)); L = length * (1 - (1 - taper) * u) * r.uniform(0.72, 1.08); d = np.array([sg * math.sin(a), math.cos(a)]); p = np.array([x0, 0.02 + u * 0.80]); L = min(L, (0.985 - p[1]) / max(d[1], 0.05), (w / h - 0.02 if one_side else w / h / 2 - 0.01) / max(abs(d[0]), 0.05))
        q = bez(p, p + d * L * 0.55 - [0, 0.012 * L], p + d * L + [0, 0.05 * L]); c = rgb(color) * math.exp(r.normal(0, vary)) * np.exp(r.normal(0, 0.035, 3))
        if tipcolor: c = c + (rgb(tipcolor) - c) * u ** 1.5
        s.over(s.lines([(q, wide, wide * 0.55)]), np.clip(c * 0.86, 0, 1)); s.over(s.lines([(q + [0, wide * 0.12], wide * 0.42, wide * 0.2)]) * 0.85, np.clip(c * 1.18, 0, 1))
    return s


def star(name, size, color, count, wide=0.014, center="#a87848", seed=0, vary=0.12, r0=0.16, r1=0.48):
    """A shoot seen from its tip."""
    s = Cell(name, size, size, seed); r = s.rng; mid = np.array([0, 0.5])
    for ring, (lo, hi) in enumerate(((0.75, 1.0), (0.5, 0.85), (0.3, 0.6))):
        for j in range(count):
            a = (j + r.random() * 0.8) / count * 2 * math.pi + ring; d = np.array([math.cos(a), math.sin(a)]); q = np.stack([mid + d * r0 * 0.2, mid + d * r1 * r.uniform(lo, hi) * 0.6, mid + d * r1 * r.uniform(lo, hi)]); c = rgb(color) * math.exp(r.normal(0, vary)) * (0.8 + 0.14 * ring)
            s.over(s.lines([(q, wide, wide * 0.6)]), np.clip(c, 0, 1)); s.over(s.lines([(q, wide * 0.4, wide * 0.2)]) * 0.7, np.clip(c * 1.2, 0, 1))
    if center: t = np.linspace(0, 2 * math.pi, 20); s.over(s.poly(np.stack([np.cos(t) * 0.035, 0.5 + np.sin(t) * 0.035], 1)), rgb(center))
    return s


def cords(name, w, h, color, tip, seed=0, levels=3, count=11, angle=30, length=0.42, wide=0.02, flat=False, woody="#7a6248", vary=0.10):
    """Scale leaves on branching cords: junipers, and the flat fans of arborvitae."""
    s = Cell(name, w, h, seed); r = s.rng; todo = []

    def grow(p, a, L, lv, wd):
        n = max(4, int(L / 0.03)); line = [np.array(p, float)]; bend = r.normal(0, 0.10) - 0.45 * a / n * (0 if flat else 1)
        for _ in range(n): a += bend / n * 3 + r.normal(0, 0.035); line.append(line[-1] + np.array([math.sin(a), math.cos(a)]) * L / n)
        line = np.array(line)
        if lv > 0:
            k = max(2, round(count * (L / 0.8) ** 0.8)) if lv == levels else max(2, round(L / (0.045 if flat else 0.05))); sg = 1 if r.random() < 0.5 else -1
            for j in range(k):
                u = 0.10 + 0.82 * (j + 0.5 + r.normal(0, 0.12)) / k; i = min(int(u * n), n - 1); sg = -sg; d = line[i + 1] - line[i]; b = math.atan2(d[0], d[1]); shrink = (1 - 0.72 * u) if not flat else (1 - 0.62 * u) * (0.62 + 0.38 * min(1, u * 3))
                grow(line[i], b + sg * math.radians(r.normal(angle, 6)), max(L * length * shrink * r.uniform(0.75, 1.15) * (1.55 if lv == levels else 1.2), 0.035), lv - 1, wd * 0.86)
        todo.append((line, wd, lv))
    grow((0, 0.01), 0.0, 0.93, levels, wide); every = np.concatenate([l for l, _, _ in todo]); z = min(1, (w / h / 2 - wide) / np.abs(every[:, 0]).max(), (0.985 - wide) / every[:, 1].max())
    todo = [(l * [z, z], d * max(z, 0.8), v) for l, d, v in todo]; order = sorted(range(len(todo)), key=lambda i: (todo[i][2], r.random()))
    for i in order:
        line, wd, lv = todo[i]; k = len(line)
        if lv == levels: s.over(s.lines([(line[:max(3, k // 2)], wd * 0.9, wd * 0.6)]), rgb(woody))
        c0 = rgb(color) * math.exp(r.normal(0, vary)); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]); step = wd * (1.05 if flat else 0.95); shapes, lights = [], []
        s.over(s.lines([(line, wd * 0.9, wd * 0.62)]), np.clip(c0 * 0.74, 0, 1))
        for q in np.arange(0 if lv < levels else L[-1] * 0.45, L[-1], step):                   # one pair of scales after another
            p = np.array([np.interp(q, L, line[:, 0]), np.interp(q, L, line[:, 1])]); e = np.array([np.interp(q + 0.01, L, line[:, 0]), np.interp(q + 0.01, L, line[:, 1])]) - p; e = e / max(np.linalg.norm(e), 1e-9) if np.linalg.norm(e) > 1e-9 else np.array([0, 1.0]); n = np.array([-e[1], e[0]]); f = wd * (1 - 0.35 * q / L[-1])
            for sg in (1, -1): shapes.append(np.stack([p, p + n * sg * f * 0.56 + e * f * 0.45, p + n * sg * f * 0.34 + e * f * 1.25])); lights.append(np.stack([p + e * f * 0.2, p + n * sg * f * 0.34 + e * f * 0.5, p + n * sg * f * 0.22 + e * f * 1.0]))
        if not shapes: continue
        yy = 1 - np.mgrid[0:s.H, 0:s.W][0] / s.H; g = np.clip((np.linalg.norm(np.stack([np.zeros_like(yy) + 0, yy], -1), axis=-1) - 0.2) / 0.8, 0, 1)[..., None] * (0.85 if lv == 0 else 0.35); cc = c0 * (1 - g) + rgb(tip) * g
        s.over(s.poly(*shapes), np.clip(cc, 0, 1)); s.over(s.poly(*lights) * 0.5, np.clip(cc * 1.28, 0, 1))
    # keep inside the cell
    return s


def corolla(name, size, petals, color, center, shape, spread=1.0, vein=None, spots=None, eye=None, eye_r=0.05, inner=0.02, edge=None, notch=0.0, seed=0, stamens=None, overlap=1.0, radius=0.47, blunt=0):
    """A flower seen from the front."""
    s = Cell(name, size, size, seed); r = s.rng; mid = np.array([0, 0.5]); yy, xx = np.mgrid[0:s.H, 0:s.W]; D = np.hypot((xx - s.W / 2) / s.H, 1 - yy / s.H - 0.5) / radius
    for j in list(range(0, petals, 2)) + list(range(1, petals, 2)):
        a = j / petals * 2 * math.pi + r.normal(0, 0.03); d = np.array([math.sin(a), math.cos(a)]); n = np.array([d[1], -d[0]]); L = radius * r.uniform(0.93, 1.03); t = np.linspace(0, 1, 60); from scipy.interpolate import PchipInterpolator
        hw = np.maximum(PchipInterpolator(np.linspace(0, 1, len(shape)), shape)(t), 0) * L * math.tan(math.pi / petals) * overlap * (np.sqrt(np.maximum(1 - t ** blunt, 0)) if blunt else 1); line = mid + d * (inner + t * (L - inner))[:, None]; end = [mid + d * (L * (1 - notch))] if notch else []
        q = np.concatenate([line + n * hw[:, None], np.array(end).reshape(-1, 2), (line - n * hw[:, None])[::-1]]); m = s.poly(q); f = np.clip(D, 0, 1)[..., None]; c = rgb(center) * (1 - f) + rgb(color) * f; c = c * (math.exp(r.normal(0, 0.025)) + 0.012 * s.noise(12, j) + 0.012 * s.noise(1.5, j + 9))[..., None]
        if vein: c = c * (1 - (V := (0.4 * s.lines([(bez(mid, mid + d * L * 0.5 + n * k * L * 0.12, mid + d * L * 0.93 + n * k * L * 0.32), 0.006, 0.002) for k in (-1, -0.5, 0, 0.5, 1)]) * (1 - 0.6 * np.clip(D, 0, 1)))[..., None])) + rgb(vein) * V
        shade = 1 - 0.16 * nd.gaussian_filter(np.clip(s.a - m, 0, 1), 5); s.c *= 1 - 0.34 * (nd.gaussian_filter(m, 7) * (1 - m))[..., None]; s.over(m, np.clip(c, 0, 1))
        if spots and j in spots[1]:
            for _ in range(26): p = mid + d * L * r.uniform(0.2, 0.72) + n * r.normal(0, 0.05) * L; tt = np.linspace(0, 6.28, 8); q = r.uniform(0.004, 0.008); s.over(s.poly(np.stack([p[0] + np.cos(tt) * q, p[1] + np.sin(tt) * q], 1)) * 0.7 * m, rgb(spots[0]))
    if eye:
        t = np.linspace(0, 6.28, 40); e = s.poly(np.stack([np.cos(t) * eye_r, 0.5 + np.sin(t) * eye_r], 1)); s.over(e, np.clip(rgb(eye) * (1 + 0.16 * s.noise(1.6, 3))[..., None], 0, 1))
    if stamens:
        col, n, L = stamens
        for j in range(n): a = r.random() * 6.28; d = np.array([math.cos(a), math.sin(a)]); l = L * r.uniform(0.6, 1); s.over(s.lines([(np.stack([mid, mid + d * l * 0.5, mid + d * l]), 0.006, 0.005)]) * 0.9, rgb(col) * 1.0); tt = np.linspace(0, 6.28, 9); p = mid + d * l; s.over(s.poly(np.stack([p[0] + np.cos(tt) * 0.012, p[1] + np.sin(tt) * 0.012], 1)), rgb(eye or col))
    return s


def cluster(name, size, petal, center, count, flower, reach=0.44, seed=0, green="#8fa562", petals=5, buds=0.12, lace=0.0):
    """A head of many small flowers from above, with a little green between them."""
    s = Cell(name, size, size, seed); r = s.rng; spots = []; tries = 0
    while len(spots) < count and tries < 9000:
        tries += 1; a = r.random() * 6.28; q = math.sqrt(r.random()) * reach * (1 + 0.10 * math.sin(a * 3 + seed) + 0.07 * math.sin(a * 7)); p = np.array([math.cos(a) * q, 0.5 + math.sin(a) * q])
        if all(np.hypot(*(p - o)) > flower * (1.5 - lace) for o in spots): spots.append(p)
    s.over(s.lines([(bez((0, 0.5), (p * [0.45, 1] + [0, 0]), p), 0.006, 0.0045) for p in spots]), rgb(green))
    for p in spots:
        if r.random() < buds:
            t = np.linspace(0, 6.28, 12); s.over(s.poly(np.stack([p[0] + np.cos(t) * flower * 0.4, p[1] + np.sin(t) * flower * 0.4], 1)), rgb(petal) * np.array([0.93, 0.97, 0.80])); continue
        a0, c = r.random() * 6.28, rgb(petal) * r.uniform(0.93, 1.0); shapes = []
        for j in range(petals):
            a = a0 + j / petals * 2 * math.pi; d = np.array([math.cos(a), math.sin(a)]); t = np.linspace(0, 2 * math.pi, 14); n = np.array([-d[1], d[0]]); o = p + d * flower * 0.58; shapes.append(o + d * (np.cos(t) * flower * 0.46)[:, None] + n * (np.sin(t) * flower * 0.36)[:, None])
        m = s.poly(*shapes); s.c *= 1 - 0.10 * (nd.gaussian_filter(m, 3) * (1 - m))[..., None]; s.over(m, np.clip(c, 0, 1)); t = np.linspace(0, 6.28, 10); s.over(s.poly(np.stack([p[0] + np.cos(t) * flower * 0.19, p[1] + np.sin(t) * flower * 0.19], 1)), rgb(center) * r.uniform(0.9, 1.08))
        k = [(np.stack([p, p + np.array([math.cos(b), math.sin(b)]) * flower * 0.8]), 0.004, 0.003) for b in r.random(5) * 6.28]; s.over(s.lines(k) * 0.55, rgb("#efe9c4"))
    return s


def lobed(name, size, lobes, color, vein, cut=0.55, sub=3, gap=0.0, seed=0, width=0.34, base=0.30, tip=None, mottle=0.03, round_=0.6, strength=0.45, fingers=0.0):
    """A hand-shaped leaf with cut lobes. lobes: (angle, length)."""
    s = Cell(name, size, size, seed); r = s.rng; o = np.array([0, base]); shapes, ribs = [], [([(0, 0), (0, base * 0.6), (0, base)], 0.016, 0.014)]
    for a, L in lobes:
        a = math.radians(a); d = np.array([math.sin(a), math.cos(a)]); n = np.array([d[1], -d[0]]); t = np.linspace(0, 1, 90); saw = sum(np.exp(-((t - u) / 0.075) ** 2) for u in np.linspace(0.62, 0.93, sub)) * 0.10 if sub else 0
        hw = L * width * (np.sin(np.pi * np.clip(t ** (1 / (1 - cut * 0.55)) * 0.86 + 0.02, 0, 1)) ** 0.9) * (1 + saw) + L * 0.02 * (1 - t); hw *= np.clip((1 - t) / 0.16, 0, 1) ** round_
        q = o + d * (t * L)[:, None]; shapes.append(np.concatenate([q + n * hw[:, None], (q - n * hw[:, None])[::-1]])); ribs.append((q[:85:6], 0.010, 0.003))
        for sg in (1, -1) if fingers else ():                          # each lobe splits again near its end
            g = math.radians(33); f = d * math.cos(g) + n * sg * math.sin(g); l = L * fingers; p = o + d * L * 0.50; k = np.linspace(0, 1, 30); fw = l * 0.24 * np.sin(np.pi * np.clip(k ** 0.8 * 0.80 + 0.10, 0, 1)) * np.clip((1 - k) / 0.22, 0, 1) ** 0.6 * (1 + 0.25 * np.exp(-((k - 0.62) / 0.09) ** 2)); z = p + f * (k * l)[:, None]; shapes.append(np.concatenate([z + np.array([f[1], -f[0]]) * fw[:, None], (z - np.array([f[1], -f[0]]) * fw[:, None])[::-1]])); ribs.append((z[:27], 0.006, 0.002))
        for u in (0.42, 0.58, 0.72) if not fingers else (0.7,):
            for sg in (1, -1): p = q[int(u * 89)]; e = q[min(int((u + 0.2) * 89), 88)] + n * sg * hw[min(int((u + 0.16) * 89), 88)] * 0.85; ribs.append((bez(p, (p + e) / 2 + d * 0.01, e), 0.005, 0.002))
    t = np.linspace(0, 6.28, 40); hub = (1 - cut) * np.mean([l for _, l in lobes]) * 0.62
    if hub > 0.02: shapes.append(np.stack([np.cos(t) * hub, base + np.sin(t) * hub * 0.9], 1))
    m = s.poly(*shapes); R = s.lines(ribs); m = np.maximum(m, s.lines(ribs[:1])); soft = nd.gaussian_filter(R, 0.014 * s.H); soft /= soft.max(); c = rgb(color) * (1 + mottle * s.noise(20, 1) + 0.035 * s.noise(1.6, 2))[..., None] * (1 - 0.2 * soft * (1 - R))[..., None]
    if tip: yy, xx = np.mgrid[0:s.H, 0:s.W]; D = np.clip(np.hypot((xx - s.W / 2) / s.H, 1 - yy / s.H - base) / 0.6, 0, 1)[..., None]; c = c * (1 - D ** 2) + rgb(tip) * D ** 2
    v = (strength * R)[..., None]; s.over(m, np.clip(c * (1 - v) + rgb(vein) * v, 0, 1)); return s


def spike(name, w, h, petal, calyx, stem, whorls=9, seed=0, y0=0.12):
    """The flower spike of catmint: loose whorls of small two-lipped flowers."""
    s = Cell(name, w, h, seed); r = s.rng; s.over(s.lines([([(0, 0), (0.004, 0.5), (0, 0.97)], 0.014, 0.006)]), rgb(stem))
    for j in range(whorls):
        u = y0 + (0.97 - y0) * ((j + 0.5) / whorls) ** 0.9; k = 1 - 0.62 * j / whorls
        for _ in range(round(9 * k) + 2):
            x = r.uniform(-1, 1) * 0.085 * k; y = u + r.normal(0, 0.010); a = math.atan2(x, 0.05) + r.normal(0, 0.2); d = np.array([math.sin(a), math.cos(a)]); L = 0.040 * k + 0.012; q = np.stack([(x * 0.3, y - 0.006), (x * 0.7, y + 0.004), np.array([x, y]) + d * L * 0.4]); s.over(s.lines([(q, 0.012, 0.014)]), rgb(calyx) * r.uniform(0.85, 1.15))
            if r.random() < 0.8: p = np.array([x, y]) + d * L * 0.4; t = np.linspace(0, 6.28, 14); n = np.array([d[1], -d[0]]); c = rgb(petal) * r.uniform(0.85, 1.12); s.over(s.poly(p + d * (np.cos(t) * L * 0.55 + L * 0.4)[:, None] + n * (np.sin(t) * L * 0.30)[:, None]), np.clip(c, 0, 1)); s.over(s.poly(p + d * (np.cos(t) * L * 0.2 + L * 0.75)[:, None] + n * (np.sin(t) * L * 0.16)[:, None]) * 0.6, np.clip(c * 1.25, 0, 1))
    return s


def raceme(name, w, h, bell, stem, seed=0):
    """Pieris: hanging strings of small white urns. Drawn hanging from the bottom edge upward, so it is placed upside down."""
    s = Cell(name, w, h, seed); r = s.rng
    for k, x0 in enumerate((-0.10, 0.09, -0.03, 0.03, 0.0)):
        L = r.uniform(0.7, 0.95); q = bez((0, 0.01), (x0 * 1.4, L * 0.4), (x0 * 1.7, L)); s.over(s.lines([(q, 0.012, 0.006)]), rgb(stem))
        for j in range(25):
            u = 0.08 + 0.88 * j / 25; p = q[int(u * 13)] * (1 - (u * 13) % 1) + q[min(int(u * 13) + 1, 13)] * ((u * 13) % 1); sg = 1 if j % 2 else -1; d = np.array([sg * 0.72, 0.62 + r.normal(0, 0.1)]); d /= np.linalg.norm(d); l = 0.092 * (1 - 0.35 * u); n = np.array([d[1], -d[0]]); t = np.linspace(0, 1, 12); hw = l * 0.33 * np.interp(t, [0, 0.3, 0.75, 0.9, 1], [0.35, 1, 0.75, 0.45, 0.6]); b = p + d * (0.012 + t * l)[:, None]
            c = rgb(bell) * r.uniform(0.9, 1.0); s.over(s.poly(np.concatenate([b + n * hw[:, None], (b - n * hw[:, None])[::-1]])), c); s.over(s.lines([(b[2:9] + n * l * 0.12, l * 0.14, l * 0.1)]) * 0.5, np.clip(c * 1.06, 0, 1)); s.over(s.lines([(b[:3], l * 0.30, l * 0.5)]) * 0.8, rgb(stem) * 1.1)
    return s


def job(j):
    fn, a, k = j; CELLS.clear(); s = fn(*a, **k); return s.name, s.w, s.h, *finish(s)


def paint(only):
    """Collects what there is to draw, then draws it on several cores."""
    from multiprocessing import get_context
    jobs = []; g = globals(); kinds = ("lace", "blade", "cluster", "needles", "star", "cords", "corolla", "lobed", "trifoliate", "columbine", "spike", "raceme"); real = {k: g[k] for k in kinds}
    for k in kinds: g[k] = lambda *a, _f=real[k], **kw: jobs.append((_f, a, kw))
    everything(); g.update(real); jobs = [j for j in jobs if not only or j[1][0] in only]
    with get_context("fork").Pool(6) as p: return {r[0]: r[1:] for r in p.imap_unordered(job, jobs)}


def everything():
    OV, LAN, OB = [0.0, 0.62, 0.95, 1.0, 0.86, 0.55, 0.0], [0.0, 0.5, 0.85, 1.0, 0.9, 0.6, 0.0], [0.0, 0.42, 0.74, 0.97, 1.0, 0.72, 0.0]
    lace("lace-1", 1, "#6a1f2b", "#a8424c"); lace("lace-2", 2, "#752532", "#b04a50"); lace("lace-3", 3, "#5b1b28", "#9a3a46")
    blade("hydrangea-1", 300, 440, 0.62, [0.05, 0.72, 1.0, 0.97, 0.72, 0.34, 0.0], "#6c9642", "#b9cf86", 8, 52, 0.30, 0.97, 34, 0.06, 0.012, quilt=0.30, forked=True, tip="#7ba650")
    blade("hydrangea-2", 300, 440, 0.58, [0.05, 0.66, 0.97, 1.0, 0.76, 0.36, 0.0], "#78a34c", "#c4d794", 8, 50, 0.32, 0.97, 32, 0.06, 0.012, quilt=0.30, forked=True, tip="#93b85e", seed=4)
    cluster("hydrangea-bud", 200, "#a3ba6c", "#86a254", 330, 0.030, 0.40, 3, green="#7f9c4e", buds=0.9, petals=4, lace=0.85)
    needles("spruce-comb-1", 200, 400, "#8fa9ad", "#8a6d50", 46, 0.40, 58, 0.0135, seed=1); needles("spruce-comb-2", 200, 400, "#82a0a4", "#86694c", 44, 0.40, 55, 0.0135, seed=2)
    needles("spruce-new", 160, 300, "#a9c4b4", "#a58a5e", 34, 0.42, 40, 0.017, seed=3, tipcolor="#c0d6bd", vary=0.07); star("spruce-end", 256, "#93aeb2", 26, 0.0135, "#a87848", 1); star("spruce-end-new", 220, "#b0cab8", 24, 0.017, "#b98e58", 2, vary=0.07)
    cords("juniper-1", 300, 480, "#5e7a5c", "#86a07c", 1); cords("juniper-2", 300, 480, "#56745a", "#7d9a7c", 2); cords("juniper-3", 260, 480, "#67825c", "#93a880", 3, count=9, angle=26)
    cords("juniper-gold-1", 300, 480, "#93a040", "#d3c65a", 11, angle=33); cords("juniper-gold-2", 300, 480, "#a3a842", "#dccf66", 12, angle=34)
    cords("arborvitae-1", 380, 480, "#5f7f3a", "#93ab52", 21, count=13, angle=40, length=0.50, wide=0.0225, flat=True); cords("arborvitae-2", 380, 480, "#698940", "#9db65c", 22, count=12, angle=38, length=0.52, wide=0.0225, flat=True)
    blade("pieris", 130, 400, 0.235, [0.08, 0.40, 0.72, 1.0, 0.95, 0.6, 0.0], "#3f6433", "#8da668", 10, 60, 0.2, 0.9, 40, 0.05, 0.004, mid=0.013, side=0.003, strength=0.4, quilt=0.10)
    blade("pieris-new", 120, 360, 0.24, [0.08, 0.40, 0.72, 1.0, 0.92, 0.55, 0.0], "#a8573a", "#d29a68", 9, 60, 0.2, 0.9, 30, 0.04, 0.004, mid=0.013, side=0.003, strength=0.4, quilt=0.10, tip="#b8653e", gradient="#9c8a48"); raceme("pieris-flower", 260, 420, "#f1efe2", "#9db073")
    blade("holly-1", 130, 230, 0.46, [0.12, 0.62, 0.92, 1.0, 0.95, 0.72, 0.0], "#34572f", "#7f9a5e", 5, 55, 0.2, 0.8, 12, 0.07, 0.008, mid=0.016, side=0.004, strength=0.30, quilt=0.08); blade("holly-2", 130, 230, 0.44, [0.12, 0.60, 0.90, 1.0, 0.95, 0.70, 0.0], "#6f9643", "#a9c274", 5, 55, 0.2, 0.8, 12, 0.07, 0.008, mid=0.016, side=0.004, strength=0.30, quilt=0.08)
    blade("azalea", 130, 300, 0.36, [0.05, 0.45, 0.8, 1.0, 0.95, 0.62, 0.0], "#5c8a3c", "#a6c178", 6, 50, 0.3, 0.9, mid=0.016, side=0.004, strength=0.35, quilt=0.15, tip="#7ba04a"); corolla("azalea-flower", 300, 5, "#e9a3ba", "#d77f9f", [1.25, 1.18, 1.04, 0.92, 0.80, 0.60], blunt=8, spots=("#a83a6c", (0, 1, 4)), vein="#c96f92", overlap=0.80, stamens=("#f0bccd", 7, 0.24), inner=0.0)
    blade("grass", 56, 1000, 0.046, [0.75, 0.95, 1.0, 1.0, 0.92, 0.7, 0.35, 0.0], "#6d9440", "#c9d8a4", 0, mid=0.0095, side=0.0012, parallel=5, strength=0.75, quilt=0.0, net=0.2, tip="#86a850", gradient="#a9b86e"); blade("yucca", 90, 900, 0.088, [0.55, 0.72, 0.92, 1.0, 0.94, 0.66, 0.0], "#7d9a7c", "#b3c4a0", 0, mid=0.004, side=0.0012, parallel=8, strength=0.35, quilt=0.0, net=0.2, edge="#c9cf9e", edge_w=0.0016)
    blade("viburnum-1", 330, 400, 0.72, [0.10, 0.72, 0.98, 1.0, 0.82, 0.45, 0.0], "#5f8b3a", "#a9c47a", 8, 46, 0.10, 1.0, 11, 0.13, 0.022, side=0.0075, quilt=0.42, forked=True); blade("viburnum-2", 330, 400, 0.68, [0.10, 0.68, 0.95, 1.0, 0.84, 0.46, 0.0], "#6b9742", "#b5cd86", 8, 46, 0.10, 1.0, 11, 0.13, 0.022, side=0.0075, quilt=0.42, forked=True, seed=5)
    cluster("cyme-1", 360, "#f6f4e8", "#e2dca6", 150, 0.036, 0.44, 1, lace=0.45, buds=0.06); cluster("cyme-2", 360, "#f4f1e2", "#ddd8a0", 140, 0.037, 0.43, 2, buds=0.16, lace=0.45); cluster("cyme-3", 300, "#f3f1e3", "#cfd596", 90, 0.044, 0.42, 3, petals=4, buds=0.12, lace=0.45)
    blade("hazel-1", 350, 400, 0.78, [0.22, 0.70, 0.95, 1.0, 0.90, 0.58, 0.0], "#719a42", "#c2d58c", 6, 44, 0.05, 1.0, 9, 0.10, 0.012, side=0.0075, quilt=0.42, skew=1.0, forked=True, tip="#82a94e"); blade("hazel-2", 350, 400, 0.72, [0.22, 0.66, 0.90, 1.0, 0.92, 0.60, 0.0], "#7fa64c", "#cbdc98", 6, 44, 0.05, 1.0, 9, 0.10, 0.012, side=0.0075, quilt=0.42, skew=-1.0, forked=True, seed=3)
    blade("forsythia-1", 170, 440, 0.32, [0.05, 0.38, 0.78, 1.0, 0.92, 0.55, 0.0], "#648f3a", "#abc676", 7, 48, 0.35, 0.92, 20, 0.08, 0.010, quilt=0.2, side=0.0045, tip="#76a046"); blade("forsythia-2", 170, 440, 0.30, [0.05, 0.36, 0.74, 1.0, 0.93, 0.52, 0.0], "#749f44", "#b7cf84", 7, 48, 0.35, 0.92, 18, 0.08, 0.010, quilt=0.2, side=0.0045, seed=2)
    blade("dogwood", 240, 400, 0.52, [0.05, 0.62, 0.96, 1.0, 0.78, 0.38, 0.0], "#76a048", "#bcd28a", 6, 42, 0.95, 0.80, quilt=0.32, side=0.0065, tip="#88ae55"); lobed("althea", 380, ((0, 0.66), (42, 0.42), (-42, 0.42)), "#74a044", "#bad288", 0.62, 3, base=0.22, width=0.30, seed=2, round_=0.8, tip="#86ae52")
    HO = [0.30, 0.88, 1.0, 0.95, 0.76, 0.42, 0.0]; blade("hosta-green", 340, 440, 0.70, HO, "#5f8f3c", "#93b566", 0, mid=0.018, side=0.0058, parallel=7, strength=0.62, quilt=0.95, wave=0.008); blade("hosta-edge", 340, 440, 0.66, HO, "#4f8038", "#8aac62", 0, mid=0.018, side=0.0058, parallel=7, strength=0.62, quilt=0.95, edge="#edefd2", edge_w=0.035, wave=0.010); blade("hosta-blue", 360, 440, 0.76, HO, "#6d9079", "#9db8a0", 0, mid=0.018, side=0.0058, parallel=8, strength=0.55, quilt=0.95, wave=0.006)
    trio = lambda n, c, v, sd: trifoliate(n, 360, c, v, sd); trio("barren-1", "#4c7a34", "#94b16a", 1); trio("barren-2", "#5e8e3e", "#a3bf78", 2); corolla("barren-flower", 180, 5, "#f2cf2e", "#eec01f", [0.35, 0.8, 1.0, 0.8, 0.2], overlap=0.86, eye="#d9a824", eye_r=0.07, stamens=("#e8bb2a", 16, 0.15))
    blade("pachysandra", 220, 400, 0.46, [0.10, 0.28, 0.52, 0.86, 1.0, 0.70, 0.0], "#4d7d38", "#93b46a", 4, 40, 0.4, 0.9, 7, 0.16, 0.02, quilt=0.2, side=0.005, tip="#6b983f"); blade("catmint", 190, 240, 0.66, [0.35, 0.95, 1.0, 0.9, 0.68, 0.36, 0.0], "#8da383", "#bccbad", 5, 48, 0.2, 0.95, 9, 0.12, 0.015, quilt=0.45, side=0.008); spike("catmint-1", 150, 520, "#8a78c8", "#8a5f8c", "#8a9a7c", 9, 1); spike("catmint-2", 150, 520, "#9484d0", "#93688f", "#8a9a7c", 8, 2)
    G = tuple((a, l) for a, l in ((0, 0.62), (48, 0.60), (-48, 0.60), (98, 0.50), (-98, 0.50), (145, 0.34), (-145, 0.34))); lobed("geranium-1", 420, G, "#5c8a3e", "#a5c07c", 0.86, 3, base=0.36, width=0.125, fingers=0.46, seed=1, tip="#6b9a48"); lobed("geranium-2", 420, G, "#6b9a48", "#b0ca88", 0.86, 3, base=0.36, width=0.12, fingers=0.48, seed=7)
    corolla("geranium-flower", 240, 5, "#b266a8", "#d9b4d4", [0.40, 0.74, 0.96, 1.0, 0.92, 0.80], blunt=8, vein="#7d3b80", eye="#d6d0a0", eye_r=0.022, stamens=("#8b5a92", 9, 0.10), overlap=0.80)
    columbine("columbine-1", 380, "#7f9f72", "#b3c8a0", 1); corolla("columbine-front", 220, 5, "#6d63b4", "#7a70c0", [0.25, 0.8, 1.0, 0.75, 0.35, 0.0], overlap=0.62, vein="#544a9a", eye="#eee6b8", eye_r=0.03); corolla("columbine-cup", 180, 5, "#e8e4ee", "#d6cfe6", [0.7, 0.95, 1.0, 0.8, 0.2], overlap=0.95, eye="#e2c342", eye_r=0.09, stamens=("#e2c342", 12, 0.16))
    blade("daffodil", 60, 800, 0.060, [0.9, 1.0, 1.0, 1.0, 0.95, 0.8, 0.0], "#6a9058", "#93b080", 0, mid=0.004, side=0.0012, parallel=5, strength=0.3, quilt=0.0, net=0.2, tip="#8fa35a"); blade("lambsear", 160, 400, 0.34, [0.22, 0.5, 0.82, 1.0, 0.92, 0.6, 0.0], "#a9b8a4", "#c9d3c2", 6, 50, 0.3, 0.9, mid=0.018, side=0.004, strength=0.35, quilt=0.3, net=1.2, mottle=0.03)
    blade("spirea-1", 130, 260, 0.42, [0.05, 0.5, 0.9, 1.0, 0.82, 0.45, 0.0], "#96ab3c", "#c4d07a", 5, 45, 0.2, 0.95, 10, 0.18, 0.02, quilt=0.25, side=0.005, tip="#a8b344"); blade("spirea-2", 130, 260, 0.40, [0.05, 0.5, 0.9, 1.0, 0.82, 0.45, 0.0], "#b2833f", "#d6b070", 5, 45, 0.2, 0.95, 10, 0.18, 0.02, quilt=0.25, side=0.005, tip="#b8683a")


def trifoliate(name, size, color, vein, seed):
    s = Cell(name, size, size, seed); r = s.rng; o = np.array([0, 0.36]); shapes, ribs = [], [([(0, 0), (0, 0.2), (0, 0.36)], 0.013, 0.011)]
    for a, L, w in ((0, 0.58, 0.50), (78, 0.50, 0.52), (-78, 0.50, 0.52)):
        a = math.radians(a + r.normal(0, 3)); d = np.array([math.sin(a), math.cos(a)]); n = np.array([d[1], -d[0]]); q, hw = outline(L * w * 1.55, [0.05, 0.25, 0.62, 0.95, 1.0, 0.75, 0.0], 5, 0.26, 0.035, y0=0, y1=1); q = o + n * q[:, :1] + d * q[:, 1:] * L * 0.97; shapes.append(q); ribs.append((np.stack([o, o + d * L * 0.5, o + d * L * 0.93]), 0.010, 0.003))
        for u in (0.25, 0.42, 0.58, 0.72):
            for sg in (1, -1): p = o + d * L * u; e = o + d * L * (u + 0.20) + n * sg * float(hw(u + 0.18)) * 0.9; ribs.append((bez(p, (p + e) / 2 + d * 0.012, e), 0.0055, 0.002))
    m = np.maximum(s.poly(*shapes), s.lines(ribs[:1])); R = s.lines(ribs); soft = nd.gaussian_filter(R, 0.012 * s.H); soft /= soft.max(); c = rgb(color) * (1 + 0.07 * s.noise(20, 1) + 0.035 * s.noise(1.6, 2))[..., None] * (1 - 0.35 * soft * (1 - R))[..., None]; v = (0.5 * R)[..., None]; s.over(m, np.clip(c * (1 - v) + rgb(vein) * v, 0, 1)); return s


def columbine(name, size, color, vein, seed):
    """Three stalked groups of three round, notched leaflets."""
    s = Cell(name, size, size, seed); r = s.rng; hub = np.array([0, 0.34]); shapes, ribs = [], [([(0, 0), (0, 0.2), (0, 0.34)], 0.012, 0.010)]
    for a, L in ((0, 0.15), (84, 0.075), (-84, 0.075)):
        a = math.radians(a); d = np.array([math.sin(a), math.cos(a)]); o = hub + d * L; ribs.append((np.stack([hub, hub + d * L / 2, o]), 0.009, 0.008))
        for b, l in ((0, 0.26), (64, 0.23), (-64, 0.23)):
            c = a + math.radians(b + r.normal(0, 4)); e = np.array([math.sin(c), math.cos(c)]); n = np.array([e[1], -e[0]]); th = np.linspace(-1.15, 1.15, 90); rad = l * (0.80 + 0.13 * np.cos(th * 5.5) + 0.05 * np.cos(th * 13)) * np.cos(th * 0.42); q = np.concatenate([[o], o + e * (np.cos(th * 0.62) * rad)[:, None] + n * (np.sin(th * 0.62) * rad * 1.12)[:, None]]); shapes.append(q)
            for g in (-0.5, 0, 0.5): f = e * math.cos(g) + n * math.sin(g); ribs.append((np.stack([o, o + f * l * 0.45, o + f * l * 0.8]), 0.0055, 0.002))
    m = np.maximum(s.poly(*shapes), s.lines(ribs[:4])); R = s.lines(ribs); c = rgb(color) * (1 + 0.06 * s.noise(18, 1) + 0.03 * s.noise(1.6, 2))[..., None]; v = (0.35 * R)[..., None]; s.over(m, np.clip(c * (1 - v) + rgb(vein) * v, 0, 1)); return s


def finish(s):
    """Down to its real size. The color runs on past the outline, so that edges stay clean from afar."""
    a = s.a.reshape(s.h, SS, s.w, SS).mean((1, 3)); c = (s.c * s.a[..., None]).reshape(s.h, SS, s.w, SS, 3).mean((1, 3)) / np.maximum(a, 1e-4)[..., None]
    i = nd.distance_transform_edt(a < 0.5, return_indices=True)[1]; c = np.where((a < 0.5)[..., None], c[tuple(i)], c); return np.clip(c, 0, 1), np.clip(a, 0, 1)


def about(w, h, c, a):
    """Shape and mean color, for the program that places the leaves. hull: how far the drawing reaches left and right, from stalk to tip."""
    hull = []
    for k in range(17):
        r0, r1 = int((1 - min(1, (k + 0.6) / 16)) * (h - 1)), int((1 - max(0, (k - 0.6) / 16)) * (h - 1)) + 1; xs = np.flatnonzero((a[r0:r1] > 0.35).any(0)); hull.append([round(float(xs[0] / w), 3), round(float((xs[-1] + 1) / w), 3)] if len(xs) else [0.5, 0.5])
    return dict(aspect=round(w / h, 4), cover=round(float(a.mean()), 3), color=[round(float(v), 4) for v in (c * a[..., None]).sum((0, 1)) / a.sum()], hull=hull)


def main():
    from PIL import Image
    only = sys.argv[1].split(",") if len(sys.argv) > 1 else None; cells = paint(only)
    if only and (HERE / "leaves.png").exists():                         # draw these again in their old places
        old = json.loads((HERE / "cells.json").read_text()); im = np.asarray(Image.open(HERE / "leaves.png")).copy(); H, W = im.shape[:2]
        for n, (w, h, c, a) in cells.items(): x, y = round(old["cells"][n]["uv"][0] * W), round((1 - old["cells"][n]["uv"][3]) * H); im[y:y + h, x:x + w] = (np.dstack([c, a]) * 255 + 0.5).astype(np.uint8); old["cells"][n].update(about(w, h, c, a))
        Image.fromarray(im, "RGBA").save(HERE / "leaves.png"); (HERE / "cells.json").write_text(json.dumps(old)); return
    names = sorted(cells); gap = 8; W = 4096; x = y = row = 0; spots = {}
    for n in sorted(names, key=lambda n: -cells[n][1]):
        w, h = cells[n][:2]
        if x + w + gap > W: x, y, row = 0, y + row + gap, 0
        spots[n] = (x, y); x += w + gap; row = max(row, h)
    H = math.ceil((y + row) / 128) * 128; C, A = np.zeros((H, W, 3)), np.zeros((H, W)); info = {}
    for n, (x, y) in spots.items():
        w, h, c, a = cells[n]; C[y:y + h, x:x + w] = c; A[y:y + h, x:x + w] = a; info[n] = dict(uv=[x / W, 1 - (y + h) / H, (x + w) / W, 1 - y / H], **about(w, h, c, a))
    i = nd.distance_transform_edt(A <= 0, return_indices=True)[1]; C = np.where((A <= 0)[..., None], C[tuple(i)], C)
    out = np.dstack([C, A]); im = Image.fromarray((out * 255 + 0.5).astype(np.uint8), "RGBA")
    im.save(HERE / "leaves.png", optimize=True); (HERE / "cells.json").write_text(json.dumps(dict(size=[W, H], cells=info))); print(len(names), "cells,", W, "x", H)


if __name__ == "__main__": main()
