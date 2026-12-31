"""Draws the floral pillow cloth of the chaise: jacobean flowers in navy and slate on oatmeal cloth, after the owner's photo. Every
shape has a double outline, a cream gap between, and rows of cream dots or strokes inside. Our own drawing, not a copy of a photo.

    uv run -q --with skia-python --with numpy --with scipy --with pillow materials/fabric-floral-blue/make.py

One picture for a panel of 0.54 m. The canvas counts 1000 units each way."""
import math, pathlib
import numpy as np, skia
from PIL import Image
from scipy.ndimage import gaussian_filter

HERE, N, SIZE = pathlib.Path(__file__).parent, 2048, 0.54; rng = np.random.default_rng(4)
LINEN, CREAM, NAVY, DEEP, SLATE, PALE = "#d3c5ab", "#f7f3ea", "#2a2d3e", "#2c3a58", "#748b97", "#b0bec2"
surf = skia.Surface(N, N); C = surf.getCanvas(); C.scale(N / 1000, N / 1000); C.clear(skia.ColorWHITE)


def color(h, a=1.0): return skia.Color(int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16), int(255 * a))
def pen(h, w, a=1.0): return skia.Paint(Color=color(h, a), Style=skia.Paint.kStroke_Style, StrokeWidth=w, AntiAlias=True, StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join)
def ink(h, a=1.0): return skia.Paint(Color=color(h, a), AntiAlias=True)


def smooth(pts, closed=True):
    p, n = skia.Path(), len(pts); g = lambda i: np.asarray(pts[i % n] if closed else pts[min(max(i, 0), n - 1)], float); p.moveTo(*map(float, g(0)))
    for i in range(n if closed else n - 1): a, b, c, d = g(i - 1), g(i), g(i + 1), g(i + 2); p.cubicTo(*map(float, b + (c - a) / 6), *map(float, c - (d - b) / 6), *map(float, c))
    if closed: p.close()
    return p


def shape(pts, dark=True, gap=9, fill=None, closed=True):
    """The outline, a cream gap, and the filled body inside it."""
    p = smooth(pts, closed); h = NAVY if dark else SLATE; C.drawPath(p, pen(h, gap * 2 + 5)); C.drawPath(p, pen(CREAM, gap * 2 - 1)); C.drawPath(p, ink(fill or h)); return p


def turned(cx, cy, a, pts): return [(cx + x * math.cos(a) - y * math.sin(a), cy + x * math.sin(a) + y * math.cos(a)) for x, y in pts]
def dots(x0, y0, x1, y1, n, r=3.4, h=CREAM):
    for t in np.linspace(0, 1, n): C.drawCircle(x0 + (x1 - x0) * t + rng.normal() * .5, y0 + (y1 - y0) * t + rng.normal() * .5, r * rng.uniform(.8, 1.15), ink(h))
def strokes(cx, cy, r0, r1, a0, a1, n, w=2.6, h=CREAM):
    for i in range(n): a = a0 + (a1 - a0) * (i + .5) / n + rng.normal() * .012; q = r1 * rng.uniform(.9, 1.04); C.drawLine(cx + math.cos(a) * r0, cy + math.sin(a) * r0, cx + math.cos(a) * q, cy + math.sin(a) * q, pen(h, w * rng.uniform(.8, 1.2)))


def stem(pts, w=17, dark=True):
    p = smooth(pts, False); h = NAVY if dark else SLATE; C.drawPath(p, pen(h, w + 15)); C.drawPath(p, pen(CREAM, w + 8)); C.drawPath(p, pen(h, w)); m = skia.PathMeasure(p, False); L = m.getLength()
    for i in range(int(L / 13)): q, t = m.getPosTan(i * 13.0 + 6); C.drawCircle(q.fX, q.fY, 3.5, ink(CREAM))


def leaf(x, y, a, L, W, dark=True, eye=True, style="dots"):
    """A pointed leaf that starts at x, y and points along a."""
    k = [(0, 0), (.16, .30), (.40, .50), (.66, .40), (.88, .15), (1, 0), (.88, -.12), (.66, -.34), (.40, -.46), (.16, -.28)]; body = turned(x, y, a, [(u * L, v * W) for u, v in k]); p = shape(body, dark, 6)
    C.save(); C.clipPath(p, doAntiAlias=True)
    if dark: C.drawPath(smooth(turned(x, y, a, [(.1 * L, 0), (.5 * L, .5 * W), (L, .1 * W), (.5 * L, .03 * W)])), ink(DEEP))
    if eye:
        e = turned(x, y, a, [(L * (.30 + .19 * math.cos(u)), W * .23 * math.sin(u)) for u in np.linspace(0, 2 * math.pi, 13)[:-1]]); q = smooth(e); C.drawPath(q, pen(CREAM, 7)); C.drawPath(q, ink(SLATE if dark else PALE)); ex, ey = turned(x, y, a, [(L * .16, 0)])[0]; strokes(ex, ey, 4, L * .28, a - .5, a + .5, 6, 2)
        for s in (-1, 1): (x0, y0), (x1, y1) = turned(x, y, a, [(L * .52, s * W * .20), (L * .86, s * W * .04)]); dots(x0, y0, x1, y1, 5, 3)
    elif style == "dots":
        for v in (-.22, 0, .22): (x0, y0), (x1, y1) = turned(x, y, a, [(L * .2, v * W), (L * (.9 - abs(v)), v * W * .5)]); dots(x0, y0, x1, y1, max(4, int(L / 15)), 3)
    else:
        (x0, y0), = turned(x, y, a, [(L * .02, 0)]); strokes(x0, y0, L * .25, L * .85, a - .42, a + .42, 8, 2.4)
    C.restore()


def spray(x, y, a, L, dark=False):
    """A twig with five small leaves."""
    leaf(x, y, a, L, L * .52, dark, False, "strokes" if dark else "dots")
    for s in (-1, 1): leaf(*turned(x, y, a, [(-L * .10, s * L * .10)])[0], a + s * 1.05, L * .85, L * .46, dark, False, "strokes"); leaf(*turned(x, y, a, [(-L * .55, s * L * .08)])[0], a + s * 1.35, L * .80, L * .44, dark, False)


def daisy(cx, cy, R):
    """The large round flower: a toothed navy wheel with rows of dots, and a slate daisy in the middle."""
    n = 20; edge = []
    for i in range(n * 6): t = i / (n * 6); q = R * (.93 + .07 * math.cos(2 * math.pi * n * t)) * (1 - .10 * max(0, math.cos(2 * math.pi * 7 * t)) ** 10); edge.append((cx + math.cos(2 * math.pi * t) * q, cy + math.sin(2 * math.pi * t) * q))
    shape(edge, True, 7)
    for i in range(52): a = 2 * math.pi * i / 52; dots(cx + math.cos(a) * R * .56, cy + math.sin(a) * R * .56, cx + math.cos(a) * R * .86, cy + math.sin(a) * R * .86, 6, 3.1)
    for i in range(7): a = 2 * math.pi * (i + .02) / 7; C.drawLine(cx + math.cos(a) * R * .52, cy + math.sin(a) * R * .52, cx + math.cos(a) * R * .9, cy + math.sin(a) * R * .9, pen(CREAM, 6))
    for i in range(8):
        a = 2 * math.pi * i / 8 + .2; p = smooth(turned(cx, cy, a, [(R * (.31 + .19 * math.cos(u)), R * .115 * math.sin(u) * (1 + .35 * math.cos(u))) for u in np.linspace(0, 2 * math.pi, 15)[:-1]])); C.drawPath(p, pen(CREAM, 9)); C.drawPath(p, ink(SLATE)); x, y = turned(cx, cy, a, [(R * .1, 0)])[0]; strokes(x, y, R * .05, R * .28, a - .22, a + .22, 4, 2.2)
    C.drawCircle(cx, cy, R * .145, ink(CREAM)); C.drawCircle(cx, cy, R * .115, ink(NAVY))
    for i in range(16): q = R * .026 * math.sqrt(i); C.drawCircle(cx + math.cos(i * 2.4) * q, cy + math.sin(i * 2.4) * q, 2.7, ink(CREAM))


def scallop(cx, cy, r0, R, a, spread, n, dark, body=None, inner=0):
    """Half a ring of round lobes."""
    pts = []
    for i in range(n * 8 + 1): t = i / (n * 8); b = a + (t - .5) * spread; q = R * (.88 + .12 * abs(math.sin(math.pi * n * t)) ** .6); pts.append((cx + math.cos(b) * q, cy + math.sin(b) * q))
    back = [(cx + math.cos(a + s * spread) * r0, cy + math.sin(a + s * spread) * r0) for s in np.linspace(.5, -.5, 9)]; return shape(pts + back, dark, 7, body)


def carnation(cx, cy, R, a):
    """Seen from the side: a wide slate collar, a navy fan on it, and a cup."""
    scallop(cx, cy, R * .50, R, a, 3.9, 12, False); strokes(cx, cy, R * .60, R * .80, a - 1.85, a + 1.85, 56, 2.4)
    for i in range(12):
        b = a + (i + .5 - 6) / 12 * 3.9
        for q, k in ((.88, 0), (.83, -.05), (.83, .05), (.90, .08), (.90, -.08)): C.drawCircle(cx + math.cos(b + k) * R * q, cy + math.sin(b + k) * R * q, 3.0, ink(CREAM))
    scallop(cx, cy, R * .12, R * .60, a, 3.1, 7, True); strokes(cx, cy, R * .24, R * .42, a - 1.45, a + 1.45, 30, 2.4)
    for i in range(7): b = a + (i + .5 - 3.5) / 7 * 3.1; [C.drawCircle(cx + math.cos(b + k) * R * q, cy + math.sin(b + k) * R * q, 2.9, ink(CREAM)) for q, k in ((.52, 0), (.48, -.1), (.48, .1))]
    p = scallop(cx, cy, 2, R * .21, a, 2.9, 1, False, PALE); strokes(cx, cy, R * .04, R * .17, a - 1.2, a + 1.2, 10, 2)
    shape(turned(cx, cy, a + math.pi, [(-R * .02, R * .15), (-R * .02, -R * .15), (R * .22, -R * .15), (R * .42, -R * .05), (R * .42, R * .05), (R * .22, R * .15)]), True, 6); x, y = turned(cx, cy, a + math.pi, [(R * .02, 0)])[0]; x1, y1 = turned(cx, cy, a + math.pi, [(R * .34, 0)])[0]; dots(x, y, x1, y1, 6, 3); return x1, y1


def cone(cx, cy, R, a, dark):
    """A flower like an artichoke: rows of overlapping scales growing out of a cup."""
    rows = [(.98, 5, 1.25), (.72, 5, 1.35), (.46, 4, 1.35), (.20, 3, 1.2)]
    for q, n, spread in rows:
        for i in sorted(range(n), key=lambda i: -abs(i - (n - 1) / 2)):
            b = a + (i - (n - 1) / 2) / max(1, n - 1) * spread * (1.25 if q > .5 else 1.7); x, y = cx + math.cos(b) * R * q * 1.02 - math.cos(a) * R * .15, cy + math.sin(b) * R * q * 1.02 - math.sin(a) * R * .15; r = R * .27
            shape(turned(x, y, b, [(r * (math.cos(u) * (1.05 if math.cos(u) > 0 else 1.5)), r * .92 * math.sin(u)) for u in np.linspace(0, 2 * math.pi, 15)[:-1]]), dark, 6, DEEP if dark and (i + n) % 3 == 0 else None)
            if (i + n) % 2: sx, sy = turned(x, y, b, [(-r * 1.2, 0)])[0]; strokes(sx, sy, r * .7, r * 1.9, b - .36, b + .36, 7, 2.5)
            else: [C.drawCircle(*turned(x, y, b, [(r * u, r * v)])[0], 3.1, ink(CREAM)) for u, v in ((.6, 0), (.35, .4), (.35, -.4), (0, 0), (0, .55), (0, -.55), (-.35, .28), (-.35, -.28), (-.7, 0))]
    cup = [(-R * .62, 0), (-R * .50, R * .20), (-R * .30, R * .55), (R * .02, R * .80), (R * .02, R * .52), (-R * .10, R * .30), (R * .10, R * .10), (-R * .10, -R * .10), (R * .06, -R * .34), (-R * .06, -R * .52), (R * .04, -R * .78), (-R * .30, -R * .55), (-R * .50, -R * .20)]
    p = shape(turned(cx, cy, a, cup), not dark, 6, DEEP if not dark else None); C.save(); C.clipPath(p, doAntiAlias=True); x, y = turned(cx, cy, a, [(-R * .75, 0)])[0]; strokes(x, y, R * .30, R * .62, a - .95, a + .95, 17, 2.6); C.restore(); return x, y


def bud(cx, cy, R, a):
    """A small slate flower with three round petals."""
    for s in (-1, 1, 0): x, y = turned(cx, cy, a, [(R * .55, s * R * .55)])[0]; shape(turned(x, y, a + s * .5, [(R * .55 * math.cos(u), R * .42 * math.sin(u)) for u in np.linspace(0, 2 * math.pi, 13)[:-1]]), False, 5); [C.drawCircle(*turned(x, y, a + s * .5, [(R * u, R * v)])[0], 3, ink(CREAM)) for u, v in ((.3, 0), (.2, .2), (.2, -.2), (0, .1), (0, -.1))]
    strokes(cx, cy, R * .05, R * .5, a - .8, a + .8, 9, 2.4)


# ---- the composition, each piece where the photo has it
stem([(-20, 160), (110, 135), (215, 85), (330, 20)]); stem([(355, 20), (345, 90), (352, 150), (385, 215)]); stem([(14, 745), (40, 722), (130, 712), (215, 742), (290, 800)]); stem([(164, 590), (158, 640), (178, 690), (225, 745)]); stem([(640, 1010), (628, 930), (640, 850), (668, 785)]); stem([(425, 712), (460, 650), (505, 600)], 20)
leaf(195, 105, -2.75, 150, 92); leaf(180, 105, 2.05, 215, 120); leaf(345, 128, 2.45, 125, 78, style="strokes", eye=False); leaf(350, 128, .55, 105, 70, style="strokes", eye=False); leaf(500, 55, 1.25, 120, 74, eye=False, style="strokes"); leaf(515, 55, .32, 160, 62, eye=False, style="strokes"); leaf(520, 55, -.05, 118, 48, True, False)
carnation(425, -48, 128, math.pi / 2); spray(735, 30, -.75, 70)
cone(462, 312, 148, .48, True); spray(712, 440, .22, 82); carnation(168, 522, 158, -1.50); leaf(425, 712, -2.05, 128, 66, True, False); leaf(425, 712, -.22, 125, 60, True, False); bud(512, 588, 92, -.28)
carnation(965, 232, 165, math.pi); leaf(808, 212, math.pi, 150, 84); leaf(870, 318, 1.95, 118, 92); leaf(985, 655, -2.35, 120, 92, True, True); leaf(985, 640, 2.7, 135, 70, True, False)
cone(752, 760, 158, -.18, False); leaf(20, 740, 1.62, 160, 60); leaf(665, 1010, -.85, 100, 62, True, False, "strokes"); spray(135, 935, -2.75, 88); leaf(120, 950, 2.3, 90, 50, False, False)
daisy(392, 880, 178); carnation(1050, 930, 105, math.pi)


# ---- woven into oatmeal cloth with thick uneven threads running across
def wave(sigma, seed): a = gaussian_filter(np.random.default_rng(seed).normal(size=(N, N)), sigma, mode="wrap"); return a / a.std()
def lin(a): return np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)
def srgb(a): a = np.clip(a, 0, 1); return np.where(a <= .0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - .055)
art = lin(np.asarray(surf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType))[..., :3] / 255.0); rows = 380; y, x = np.mgrid[0:N, 0:N].astype(float)
v = (y + wave(14, 2) * 1.0) / N * rows; u = (x + wave(9, 1) * .8) / N * 520; j, i = np.floor(v).astype(int) % rows, np.floor(u).astype(int) % 520; r = np.random.default_rng(6)
slub = gaussian_filter(np.random.default_rng(8).normal(size=(rows, N)), (0, 45), mode="wrap") * 12; tone = (r.normal(size=rows)[j] * .055 + slub[j, x.astype(int)] * .085); thread = np.sqrt(np.clip(1 - ((v % 1 - .5) / .56) ** 2, 0, 1)); cross = np.sqrt(np.clip(1 - ((u % 1 - .5) / .6) ** 2, 0, 1)); over = ((i + j) % 2) * .5 + .5
z = thread * (.75 + .25 * over) + .12 * cross + .10 * slub[j, x.astype(int)]; fuzz = wave(.8, 12); base = lin(np.array([int(LINEN[q:q + 2], 16) for q in (1, 3, 5)]) / 255); cloth = np.exp(tone + .02 * fuzz) * (.80 + .20 * np.clip(z, 0, 1))
shift = (np.clip(x + (r.normal(size=rows)[j]) * 1.1, 0, N - 1)).astype(int); art = art[y.astype(int), shift]; art = np.dstack([gaussian_filter(art[..., q], .7) for q in range(3)]); blank = (art.min(2) > .93)[..., None]      # the edges step from thread to thread, as woven patterns do
out = np.where(blank, base, art * (.35 + .65 * np.ones(3)) * .93) * cloth[..., None]
Image.fromarray((srgb(out) * 255 + .5).astype(np.uint8)).save(HERE / "color.jpg", quality=92, subsampling=0)
px = SIZE / N; h = gaussian_filter(z + .05 * fuzz, .7) * .00026; gx, gy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2 / px, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2 / px; n = np.dstack([-gx, gy, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
Image.fromarray(((n * .5 + .5) * 255 + .5).astype(np.uint8)).save(HERE / "normal.jpg", quality=92, subsampling=0); Image.fromarray((np.clip(.92 - .05 * z + .02 * fuzz, 0, 1) * 255).astype(np.uint8)).save(HERE / "roughness.jpg", quality=88)
