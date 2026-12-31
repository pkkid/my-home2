"""Draws a woven runner: an original design of rosettes, small scrolls, and a cream flower border. Half the rug; the other half mirrors it.
    uv run --with numpy --with pillow --with scipy materials/rug-floral-gray/make.py"""
import pathlib, sys, math, random
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "steel-brushed")); import make; from make import noise, normal, save
make.SRC = "made for this project (materials/rug-floral-gray/make.py)"
L, W = 1.565, 0.62; NX, NY = 2048, 812; S = 3; PX = NX * S / L; R = random.Random(7)
FIELD, MID, PALE, CREAM, DARK, EDGE = 0.0, 0.34, 0.66, 0.90, 0.10, -0.10          # yarn values, colored at the end
im = Image.new("F", (NX * S, NY * S // 2 + 6), FIELD); d = ImageDraw.Draw(im)       # the upper half: v from the middle line (0) to the side (0.31)
P = lambda x, v: (x * PX, v * PX)
def blob(x, v, rad, f, col, n=72): d.polygon([P(x + rad * f(t) * math.cos(t), v + rad * f(t) * math.sin(t)) for t in (i * math.tau / n for i in range(n))], fill=col)
def dot(x, v, r, col): d.ellipse((*P(x - r, v - r), *P(x + r, v + r)), fill=col)
def petals(n, depth, turn=0.0): return lambda t: 1 - depth * (0.5 - 0.5 * math.cos(n * t + turn)) ** 1.4
def line(pts, w, col): d.line([P(*p) for p in pts], fill=col, width=max(1, int(w * PX)), joint="curve")
def leaf(x, v, a, l, col, k=0.34): c, s = math.cos(a), math.sin(a); d.polygon([P(x + c * l * t - s * l * k * math.sin(math.pi * t) * q, v + s * l * t + c * l * k * math.sin(math.pi * t) * q) for q, T in ((1, range(9)), (-1, range(8, -1, -1))) for t in (i / 8 for i in T)], fill=col)


def rosette(x, v, r, kind):
    if kind == 0:                                               # round, eight petals
        blob(x, v, r * 1.13, petals(8, 0.10), DARK); blob(x, v, r, petals(8, 0.13), CREAM); blob(x, v, r * 0.76, petals(8, 0.20, math.pi), MID); blob(x, v, r * 0.66, petals(8, 0.24, math.pi), CREAM)
        for i in range(8): a = i * math.tau / 8; leaf(x + r * 0.22 * math.cos(a), v + r * 0.22 * math.sin(a), a, r * 0.36, MID, 0.2)
        dot(x, v, r * 0.24, DARK); dot(x, v, r * 0.16, PALE)
    elif kind == 1:                                             # a diamond of leaves
        f = lambda t: 1.12 / (abs(math.cos(t)) + abs(math.sin(t))) ** 0.8 * (1 - 0.07 * (0.5 - 0.5 * math.cos(16 * t))); blob(x, v, r * 1.14, f, DARK); blob(x, v, r, f, CREAM); blob(x, v, r * 0.68, f, PALE); blob(x, v, r * 0.60, petals(4, 0.42), DARK); blob(x, v, r * 0.50, petals(4, 0.45), CREAM); dot(x, v, r * 0.13, DARK)
    else:                                                       # a small open flower
        blob(x, v, r * 1.18, petals(6, 0.2), DARK); blob(x, v, r, petals(6, 0.34), PALE); blob(x, v, r * 0.55, petals(6, 0.3, math.pi), DARK); dot(x, v, r * 0.24, CREAM)


FE = 0.0955                                                     # width of the border
FV = 0.216                                                      # the field reaches this far from the middle line
# Field: scrolls first, rosettes on top
centers = []; step = 0.1423
for i in range(13):
    if i % 2 == 0: centers += [(L - i * step, 0.0, 0.036, 1 if i % 4 == 0 else 0), (L - i * step, 0.137, 0.033, 0)]
    else: centers += [(L - i * step, 0.069, 0.034, 0), (L - i * step, 0.196, 0.028, 1)]
centers = [c for c in centers if c[0] > 0.125]
taken = [(x, v, r * 1.17) for x, v, r, _ in centers]; small = []
for k in range(60000):
    x, v = R.uniform(0.09, L + 0.01), R.uniform(-0.004, FV); r = R.choice((0.0125, 0.0100, 0.0075)) if k < 9000 else R.choice((0.0058, 0.0046, 0.0036))
    if all((x - a) ** 2 + (v - b) ** 2 > (r + c) ** 2 for a, b, c in taken): taken.append((x, v, r)); small.append((x, v, r))
for x, v, r in small:
    a, s = R.uniform(0, math.tau), R.choice((-1, 1)); col = R.choice((PALE, PALE, CREAM, MID)); q = r * 1.02
    if r > 0.012 and R.random() < 0.45: rosette(x, v, r * 0.80, 2); continue
    if r < 0.005: leaf(x - r, v, a, r * 2.0, R.choice((MID, MID, PALE)), 0.42) if r > 0.004 else dot(x, v, r * 0.62, R.choice((MID, PALE))); continue
    pts = [(x + q * (1 - 0.80 * t) * math.cos(a + s * 7.0 * t), v + q * (1 - 0.80 * t) * math.sin(a + s * 7.0 * t)) for t in (k / 18 for k in range(19))]; line(pts, 0.0021, col)
    for k in (1, 5, 9): t = k / 18; b = a + s * 7.0 * t; leaf(*pts[k], b + s * 0.5, r * 0.62, R.choice((col, PALE)), 0.42)
    dot(*pts[-1], r * 0.20, CREAM)
for x, v, r, k in centers: rosette(x, v, r, k)
# Border: cream ground between two thin guards, a vine that swings from flower to flower, corners closed by the end border
field = im.crop((int(FE * PX), 0, im.width, int((0.31 - FE) * PX)))
for e, col in ((0.0, EDGE), (0.0125, PALE), (0.0165, CREAM), (0.0200, DARK), (0.0222, CREAM), (0.0880, MID), (0.0900, CREAM), (0.0930, DARK)): d.rectangle((*P(e, -0.01), *P(L + 0.01, 0.31 - e)), fill=col)
im.paste(field, (int(FE * PX), 0))
def along(s, off):                                              # s runs along the middle of the border from the rug's middle line, round the corner, to its middle
    m = 0.0560; c = 0.31 - m
    return (m - off, s) if s < c else (m + (s - c), c + off) if s > c + 1e-9 else (m, c)
c = 0.31 - 0.0560; total = c + (L - 0.0560); n = 27; gap = total / n
def corner(s, off):
    x, v = along(s, off)
    return x, v
for i in range(n * 24):
    s0, s1 = i * gap / 24, (i + 1.3) * gap / 24
    if abs(s0 - c) < 0.018: continue
    line([corner(s0, 0.0165 * math.sin(math.pi * s0 / gap + math.pi / 2)), corner(min(s1, total), 0.0165 * math.sin(math.pi * s1 / gap + math.pi / 2))], 0.0019, MID)
for i in range(n * 6):
    s0 = (i + 0.5) * gap / 6; off = 0.0165 * math.sin(math.pi * s0 / gap + math.pi / 2); side = 1 if i % 2 else -1
    if abs(s0 - c) < 0.026: continue
    x, v = corner(s0, off); a = (math.pi / 2 if s0 < c else 0) + side * 1.05; leaf(x, v, a, 0.0150, R.choice((MID, MID, DARK, PALE)), 0.36)
for i in range(n * 2):
    s0 = (i + 0.5) * gap / 2; side = 1 if math.sin(math.pi * s0 / gap + math.pi / 2) < 0 else -1; x, v = corner(s0, side * 0.0190)
    if abs(s0 - c) < 0.034: continue
    q = 0.0062; a = R.uniform(0, math.tau); pts = [(x + q * (1 - 0.8 * t) * math.cos(a + 6.5 * t), v + q * (1 - 0.8 * t) * math.sin(a + 6.5 * t)) for t in (k / 14 for k in range(15))]; line(pts, 0.0017, PALE); leaf(*pts[0], a + 0.6, 0.007, MID, 0.4); leaf(*pts[4], a + 3.0, 0.006, PALE, 0.4)
for i in range(n + 1):
    s0 = i * gap; x, v = corner(s0, 0.0)
    if abs(s0 - c) < 0.03: continue
    r = 0.0150 if i % 2 == 0 else 0.0105; blob(x, v, r * 1.12, petals(8, 0.14), CREAM); blob(x, v, r, petals(8, 0.22), DARK if i % 2 == 0 else MID); blob(x, v, r * 0.62, petals(8, 0.28, math.pi), CREAM); dot(x, v, r * 0.26, DARK)
x, v = along(c, 0); blob(x, v, 0.027, petals(8, 0.1), CREAM); blob(x, v, 0.0235, petals(8, 0.20), DARK); blob(x, v, 0.0165, petals(8, 0.25, math.pi), CREAM); blob(x, v, 0.0095, petals(4, 0.3), MID); dot(x, v, 0.0035, DARK)

half = np.asarray(im, float)[: NY * S // 2]; a = np.concatenate([half, half[::-1]][::-1], 0); a = a.reshape(NY, S, NX, S).mean((1, 3)) if a.shape[0] == NY * S else None
# Printed on yarn: soft edges, worn unevenly, every knot a little different
sh = (NY, NX); a = nd.gaussian_filter(a, 0.55); wear = noise(sh, 90, 90, 3); fine = noise(sh, 7, 7, 4); knot = noise(sh, 1.1, 0.8, 5); inner = np.clip(a, 0, 1)
fade = np.clip(0.80 + 0.13 * wear + 0.06 * fine, 0.45, 1.0); y = np.where(a > -0.02, 0.36 + (inner - 0.36) * fade, a)
stops = np.array([-0.10, 0.0, 0.34, 0.66, 0.90, 1.2]); cols = np.array([[52, 51, 53], [73, 70, 69], [112, 107, 104], [160, 151, 143], [197, 187, 174], [206, 197, 184]]) / 255.0
c = np.stack([np.interp(y, stops, cols[:, k]) for k in range(3)], -1); c *= (1 + 0.035 * knot + 0.02 * fine)[..., None]; rib = 0.5 + 0.5 * np.cos(np.arange(NX) * math.tau / 4.0); c *= (0.955 + 0.06 * rib)[None, :, None]
h = 0.5 * rib[None, :] + 0.35 * knot + 0.5 * inner
save("rug-floral-gray", {"color": "#ffffff", "roughness": 0.92, "normal_strength": 0.5, "size_m": [L, W], "texels_per_m": 1309, "sheen": 0.15, "about": "Picture of half the runner, uv 0 to 1. The other half mirrors it"}, color=c, normal=normal(h, 1.0))
