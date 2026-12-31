"""Draws the cloth of the dinette curtains: an original print of large feathered flowers and serrated leaves in two browns on cream cotton. Repeats every 0.60 m.

    uv run -q --with skia-python --with numpy --with scipy --with pillow materials/fabric-floral-brown/make.py"""
import math, pathlib
import numpy as np, skia
from PIL import Image
from scipy.ndimage import gaussian_filter
HERE, N, SIZE = pathlib.Path(__file__).parent, 2048, 0.60; rng = np.random.default_rng(11)
CREAM, DARK, MID, PALE = "#ddd3bd", "#3c2f27", "#6d5a49", "#a8957a"
surf = skia.Surface(N, N); C = surf.getCanvas(); C.scale(N / 1000, N / 1000); C.clear(skia.ColorWHITE)
def color(h, a=1.0): return skia.Color(int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16), int(255 * a))
def ink(h, a=1.0): return skia.Paint(Color=color(h, a), AntiAlias=True)
def pen(h, w): return skia.Paint(Color=color(h), Style=skia.Paint.kStroke_Style, StrokeWidth=w, AntiAlias=True, StrokeCap=skia.Paint.kRound_Cap)


def shape(pts):
    p = skia.Path(); n = len(pts); g = lambda i: np.asarray(pts[i % n], float); p.moveTo(*map(float, g(0)))
    for i in range(n): a, b, c, d = g(i - 1), g(i), g(i + 1), g(i + 2); p.cubicTo(*map(float, b + (c - a) / 6), *map(float, c - (d - b) / 6), *map(float, c))
    p.close(); return p


def line(pts, h, w):
    p = skia.Path(); p.moveTo(*pts[0])
    for a, b in zip(pts[1:], pts[2:] + [pts[-1]]): p.quadTo(*a, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    C.drawPath(p, pen(h, w))


def petal(x, y, a, L, W, fill, vein, teeth=0):
    """A pointed petal or leaf with a light rib and side veins. teeth: how deep its edge is cut."""
    q = lambda t, s: (x + math.cos(a) * L * t - math.sin(a) * s * W, y + math.sin(a) * L * t + math.cos(a) * s * W); w = lambda t: math.sin(math.pi * t ** .75) ** .85; n = 9; L0, R0 = [], []
    for i in range(n * 2 + 1): t = i / (n * 2); k = w(t) * (1 - teeth * (i % 2)); L0.append(q(min(1, t + (.03 if i % 2 == 0 else 0)), k)); R0.append(q(min(1, t + (.03 if i % 2 == 0 else 0)), -k))
    C.drawPath(shape(L0 + R0[::-1][1:-1]), ink(fill)); line([q(.04, 0), q(.5, .03), q(.93, 0)], vein, L * .016)
    for i in range(1, 8):
        t = i / 9
        for s in (-1, 1): line([q(t, 0), q(t + .07, s * w(t) * .42), q(t + .13, s * w(min(1, t + .13)) * .78)], vein, L * .009)


def flower(x, y, R, turn):
    for ring, (r, n, fill, vein) in enumerate(((1.0, 11, DARK, CREAM), (.76, 9, MID, CREAM), (.52, 8, DARK, PALE))):
        for i in range(n): a = turn + ring * .3 + math.tau * i / n; petal(x + math.cos(a) * R * .08, y + math.sin(a) * R * .08, a + rng.normal() * .04, R * (r - .08) * rng.uniform(.94, 1.04), R * .17 * (1.05 if ring else 1.2), fill, vein, .16)
    C.drawCircle(x, y, R * .17, ink(CREAM)); C.drawCircle(x, y, R * .14, ink(MID))
    for i in range(14): a = i * 2.4; C.drawCircle(x + math.cos(a) * R * .032 * math.sqrt(i), y + math.sin(a) * R * .032 * math.sqrt(i), R * .012, ink(CREAM))


def bud(x, y, a, R):
    for k in (-.75, .75, -.38, .38, 0): petal(x, y, a + k, R, R * .2, DARK if abs(k) != .38 else MID, CREAM, .12)
    C.drawCircle(x, y, R * .16, ink(DARK))


def sprig(x, y, a, L, n=4):
    pts = []
    for i in range(12): t = i / 11; pts.append((x + math.cos(a + .5 * t) * L * t, y + math.sin(a + .5 * t) * L * t))
    line(pts, DARK, 6)
    for i in range(1, n + 1): p = pts[min(11, i * 11 // n)]; s = 1 if i % 2 else -1; petal(*p, a + .4 + s * .85, L * .55, L * .15, DARK if i % 2 else MID, CREAM, .2)


def draw():
    for x, y, a, L in ((250, 250, .5, 260), (250, 250, 2.5, 250), (740, 640, -.6, 280), (740, 640, 2.3, 270), (740, 640, 1.0, 250), (250, 250, -1.5, 240), (270, 760, -.9, 260), (760, 160, 1.3, 230), (760, 160, 3.0, 240), (270, 760, 2.0, 250), (270, 760, .6, 220)): sprig(x, y, a, L)
    flower(250, 250, 205, .2); flower(740, 640, 215, .9); bud(270, 780, -1.9, 235); bud(760, 180, -.7, 225)
    for x, y, a in ((500, 60, .4), (500, 470, 1.9), (520, 880, -.5), (20, 520, .9), (960, 400, 2.6), (40, 960, 5.1), (900, 900, 4.0)): petal(x, y, a, 150, 42, MID, CREAM, .2)


for dx in (-1000, 0, 1000):
    for dy in (-1000, 0, 1000): rng = np.random.default_rng(11); C.save(); C.translate(dx, dy); draw(); C.restore()
lin = lambda a: np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4); srgb = lambda a: np.where(a <= .0031308, a * 12.92, 1.055 * np.clip(a, 1e-9, 1) ** (1 / 2.4) - .055)
art = np.asarray(surf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType))[..., :3] / 255.; white = art.min(2) > .985; base = np.array([int(CREAM[q:q + 2], 16) for q in (1, 3, 5)]) / 255; art = np.where(white[..., None], base, art); art = lin(np.dstack([gaussian_filter(art[..., k], .8, mode="wrap") for k in range(3)]))
r = np.random.default_rng(2); T = 512; y, x = np.mgrid[0:N, 0:N]; i, j = x * T // N, y * T // N; up = gaussian_filter(((i + j) % 2) * 2. - 1, .9, mode="wrap"); fuzz = gaussian_filter(r.normal(size=(N, N)), .8, mode="wrap"); fuzz /= fuzz.std()
slub = gaussian_filter(r.normal(size=(N, N)), (.8, 60), mode="wrap"); slub /= slub.std(); cloth = 1 + .025 * slub + .02 * fuzz + .03 * up
Image.fromarray((np.clip(srgb(art * cloth[..., None]), 0, 1) * 255 + .5).astype(np.uint8)).save(HERE / "color.jpg", quality=92, subsampling=0)
h = (up * .4 + .05 * fuzz + .12 * slub) * .00012; px = SIZE / N; gx, gy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2 / px, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2 / px; n = np.dstack([-gx, gy, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
Image.fromarray(((n * .5 + .5) * 255 + .5).astype(np.uint8)).save(HERE / "normal.jpg", quality=92, subsampling=0); Image.fromarray((np.clip(.90 + .02 * fuzz, 0, 1) * 255).astype(np.uint8)).save(HERE / "roughness.jpg", quality=88)
