"""Draws the floral pillow cloth: an original jacobean print on cream linen. Large flowers and leaves on laddered, curling stems in
slate blue, gray, and dark taupe.

    uv run -q --with skia-python --with numpy --with scipy --with pillow materials/fabric-floral-cream/make.py

One picture for a panel of 0.54 m. The canvas counts 1000 units each way."""
import math, pathlib
import numpy as np, skia
from PIL import Image
from scipy.ndimage import gaussian_filter

HERE, N, SIZE = pathlib.Path(__file__).parent, 2048, 0.54; rng = np.random.default_rng(4)
LINEN = "#d6cab6"
CREAM, INK, TAUPE, GRAY, SLATE, BLUE, PALE = "#fbfaf8", "#3a3945", "#66626f", "#9698a6", "#5b769c", "#8ba8c6", "#b3c5d6"      # inks; the linen shows through them
surf = skia.Surface(N, N); C = surf.getCanvas(); C.scale(N / 1000, N / 1000); C.clear(skia.ColorWHITE)


def color(h, a=1.0): return skia.Color(int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16), int(255 * a))
def pen(h, w, a=1.0): return skia.Paint(Color=color(h, a), Style=skia.Paint.kStroke_Style, StrokeWidth=w * 1.3, AntiAlias=True, StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join)
def ink(h, a=1.0): return skia.Paint(Color=color(h, a), AntiAlias=True)


def smooth_path(pts, closed=True):
    """A soft line through points."""
    p, n = skia.Path(), len(pts); g = lambda i: np.asarray(pts[i % n] if closed else pts[min(max(i, 0), n - 1)], float); p.moveTo(*map(float, g(0)))
    for i in range(n if closed else n - 1):
        a, b, c, d = g(i - 1), g(i), g(i + 1), g(i + 2); p.cubicTo(*map(float, b + (c - a) / 6), *map(float, c - (d - b) / 6), *map(float, c))
    if closed: p.close()
    return p


def shaky(pts, amount=.8): return [(x + rng.normal() * amount, y + rng.normal() * amount) for x, y in pts]
def polar(cx, cy, r, turn=0, n=120, squash=1.0):
    """Points around a center. r(a) is the radius at angle a."""
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n; x, y = r(a) * math.cos(a), r(a) * math.sin(a) * squash; out.append((cx + x * math.cos(turn) - y * math.sin(turn), cy + x * math.sin(turn) + y * math.cos(turn)))
    return out


def dash(x, y, a, length, w, h, al=1.0):
    """One tapered stroke of the brush."""
    dx, dy = math.cos(a), math.sin(a); p = skia.Path(); q = lambda t, s: (x + dx * length * t - dy * w * s, y + dy * length * t + dx * w * s)
    p.moveTo(*q(0, -.35)); p.quadTo(*q(.55, -.75), *q(1, 0)); p.quadTo(*q(.55, .75), *q(0, .35)); p.close(); C.drawPath(p, ink(h, al))


def medallion(cx, cy, R, turn=0.0, squash=.94, petals=11):
    """A round flower: a fringe of brush strokes around a daisy."""
    at = lambda a, r: (cx + math.cos(a + turn) * r, cy + math.sin(a + turn) * r * squash)
    C.drawPath(smooth_path(polar(cx, cy, lambda a: R * (.90 + .02 * math.sin(19 * a)), turn, squash=squash)), ink(PALE, .55)); C.drawPath(smooth_path(polar(cx, cy, lambda a: R * .74, turn, squash=squash)), ink(GRAY, .55))
    for ring, (r0, r1, n, h, w) in enumerate(((.80, 1.02, 58, INK, 4.6), (.62, .84, 46, TAUPE, 4.8), (.52, .66, 40, INK, 3.4))):
        for i in range(n):
            a = 2 * math.pi * (i + .5 * ring + rng.normal() * .10) / n; x, y = at(a, R * (r0 + rng.normal() * .008)); dash(x, y, math.atan2(math.sin(a + turn) * squash, math.cos(a + turn)), R * (r1 - r0) * rng.uniform(.8, 1.08), w * R / 110, h, .92)
    C.drawPath(smooth_path(polar(cx, cy, lambda a: R * (.47 + .10 * abs(math.cos(petals * a / 2)) ** .7), turn, 220, squash)), ink("#dcdde2")); C.drawPath(smooth_path(shaky(polar(cx, cy, lambda a: R * (.47 + .10 * abs(math.cos(petals * a / 2)) ** .7), turn, 220, squash), .3)), pen(TAUPE, 2.2))
    for i in range(petals):
        a = 2 * math.pi * i / petals; x0, y0 = at(a, R * .17); x1, y1 = at(a, R * .47); C.drawLine(x0, y0, x1, y1, pen(GRAY, 7 * R / 110, .8)); C.drawLine(x0, y0, x1, y1, pen(INK, 1.6, .8))
        b = a + math.pi / petals; x0, y0 = at(b, R * .24); x1, y1 = at(b, R * .46); C.drawLine(x0, y0, x1, y1, pen(TAUPE, 1.8))
    C.drawPath(smooth_path(polar(cx, cy, lambda a: R * .17, turn, 40, squash)), ink(SLATE, .85)); C.drawPath(smooth_path(polar(cx, cy, lambda a: R * .17, turn, 40, squash)), pen(INK, 2.2))
    for i in range(9): x, y = at(i * 2.4, R * .045 * math.sqrt(i)); C.drawCircle(x, y, 2.0, ink(CREAM))


def fan(cx, cy, R, turn, wash=BLUE, lobes=7, open_=2.3, dark=True):
    """A carnation seen from the side: scalloped layers opening from a cup. turn is where it points."""
    def layer(r, n, depth, spread, inner=.12):
        pts = []
        for i in range(n * 10 + 1): t = i / (n * 10); a = turn + (t - .5) * spread; q = r * (1 - depth + depth * abs(math.sin(math.pi * n * t)) ** .55) * (1 - .16 * abs(2 * t - 1) ** 2); pts.append((cx + math.cos(a) * q, cy + math.sin(a) * q))
        return pts + [(cx + math.cos(turn + math.pi) * R * inner, cy + math.sin(turn + math.pi) * R * inner)]
    def rays(r0, r1, n, spread, h, w, al=1.0):
        for i in range(n): t = (i + .5) / n; a = turn + (t - .5) * spread + rng.normal() * .01; dash(cx + math.cos(a) * R * r0, cy + math.sin(a) * R * r0, a, R * (r1 - r0) * rng.uniform(.75, 1.05), w * R / 100, h, al)
    p = layer(R, lobes, .15, open_); C.drawPath(smooth_path(p), ink(wash, .62)); C.drawPath(smooth_path(shaky(p, .4)), pen(SLATE if wash != PALE else GRAY, 2.0, .9)); C.drawPath(smooth_path(layer(R * .92, lobes, .15, open_ * .96)), pen(CREAM, 2.4, .9)); rays(.66, .86, 34, open_ * .9, SLATE if wash != PALE else GRAY, 2.4, .75)
    p = layer(R * .70, max(4, lobes - 1), .17, open_ * .92); C.drawPath(smooth_path(p), ink(TAUPE if dark else GRAY, .92 if dark else .7)); C.drawPath(smooth_path(p), pen(INK, 2.2)); rays(.42, .64, 26, open_ * .84, CREAM, 2.0, .75)
    p = layer(R * .44, max(3, lobes - 3), .16, open_ * .8); C.drawPath(smooth_path(p), ink(PALE)); C.drawPath(smooth_path(p), pen(INK, 2.0)); rays(.16, .38, 13, open_ * .66, SLATE, 2.4, .9)
    b = turn + math.pi; cup = [(cx + math.cos(turn + s * 1.25) * R * .26, cy + math.sin(turn + s * 1.25) * R * .26) for s in (-1, -.5, 0, .5, 1)] + [(cx + math.cos(b - .5) * R * .20, cy + math.sin(b - .5) * R * .20), (cx + math.cos(b) * R * .34, cy + math.sin(b) * R * .34), (cx + math.cos(b + .5) * R * .20, cy + math.sin(b + .5) * R * .20)]
    path = smooth_path(cup); C.drawPath(path, ink(GRAY)); hatch(path, turn + 1.2, 5.5, INK, 2.2); C.drawPath(path, pen(INK, 2.4))


def hatch(path, angle, gap, h, w, al=1.0):
    """Fine parallel strokes, kept inside a shape."""
    b = path.getBounds(); cx, cy, r = b.centerX(), b.centerY(), max(b.width(), b.height()); C.save(); C.clipPath(path, doAntiAlias=True)
    for i in range(int(-r / gap), int(r / gap) + 1): o = i * gap + rng.normal() * .5; x, y = cx - math.sin(angle) * o, cy + math.cos(angle) * o; C.drawLine(x - math.cos(angle) * r, y - math.sin(angle) * r, x + math.cos(angle) * r, y + math.sin(angle) * r, pen(h, w * rng.uniform(.7, 1.2), al))
    C.restore()


def leaf(x, y, a, L, W, bend=.25, fill=PALE, heart=SLATE, eye=True):
    L, W = L * 1.22, W * 1.25
    """A pointed leaf with a double outline, one dark half, and a light eye."""
    def spine(t): o = math.sin(math.pi * t) * bend * L * .5; return x + math.cos(a) * L * t - math.sin(a) * o, y + math.sin(a) * L * t + math.cos(a) * o
    def side(s, k): return [(spine(t)[0] - math.sin(a) * s * k * W * math.sin(math.pi * t ** .8) ** .9, spine(t)[1] + math.cos(a) * s * k * W * math.sin(math.pi * t ** .8) ** .9) for t in np.linspace(.0, 1, 14)]
    whole = lambda k: smooth_path(side(1, k) + side(-1, k)[::-1][1:-1]); p = whole(1); C.drawPath(p, ink(CREAM)); C.drawPath(p, pen(TAUPE, 2.0)); q = whole(.80); C.drawPath(q, ink(fill, .9))
    half = smooth_path(side(1, .80) + [spine(t) for t in np.linspace(1, 0, 10)][1:-1]); C.drawPath(half, ink(GRAY, .8)); hatch(half, a + .9, 5, INK, 2.3); C.drawPath(q, pen(INK, 2.6))
    if eye:
        e = lambda k: smooth_path([(spine(.44)[0] + math.cos(a) * L * .24 * k * math.cos(u) - math.sin(a) * W * .42 * k * math.sin(u), spine(.44)[1] + math.sin(a) * L * .24 * k * math.cos(u) + math.cos(a) * W * .42 * k * math.sin(u)) for u in np.linspace(0, 2 * math.pi, 13)[:-1]]); C.drawPath(e(1), ink(CREAM)); C.drawPath(e(1), pen(INK, 2.0)); C.drawPath(e(.55), ink(heart, .85))
    else: C.drawPath(smooth_path([spine(t) for t in np.linspace(0, .95, 8)], False), pen(INK, 2.4))


def stem(pts, w=11):
    w *= 1.6
    """A stem of two lines with a ladder of small strokes between them. It gets thinner toward the end."""
    path = smooth_path(pts, False); m = skia.PathMeasure(path, False); L = m.getLength(); left, right, mids = [], [], []
    for i in range(int(L / 5) + 1): (p, t) = m.getPosTan(min(L, i * 5.0)); k = w * (1 - .45 * i * 5 / L) * (1 + .06 * rng.normal()) / 2; left.append((p.fX - t.fY * k, p.fY + t.fX * k)); right.append((p.fX + t.fY * k, p.fY - t.fX * k)); mids.append((p, t, k))
    body = smooth_path(left[::3] + right[::-3]); C.drawPath(body, ink(PALE, .95))
    for i, (p, t, k) in enumerate(mids):
        if i % 2 == 0: C.drawLine(p.fX - t.fY * k * .8 - t.fX * 2, p.fY + t.fX * k * .8 - t.fY * 2, p.fX + t.fY * k * .8 + t.fX * 2, p.fY - t.fX * k * .8 + t.fY * 2, pen(TAUPE, 2.2))
    for l in (left, right): C.drawPath(smooth_path(l[::3] + [l[-1]], False), pen(INK, 2.8))


def ghost(cx, cy, R, turn, h=BLUE):
    R *= 1.4
    """A pale flower without dark lines, set behind the others."""
    for i in range(5):
        a = turn + i * 2 * math.pi / 5; p = smooth_path(polar(cx + math.cos(a) * R * .52, cy + math.sin(a) * R * .52, lambda b: R * (.42 + .035 * math.sin(5 * b)), a, 40, .82)); C.drawPath(p, ink(h, .42)); C.drawPath(p, pen(h, 1.8, .8))
        for k in (-.28, 0, .28): dash(cx + math.cos(a + k) * R * .26, cy + math.sin(a + k) * R * .26, a + k, R * .42, 2.6 * R / 60, SLATE if h == BLUE else GRAY, .55)
    C.drawCircle(cx, cy, R * .17, ink(SLATE if h == BLUE else GRAY, .8)); C.drawCircle(cx, cy, R * .08, ink(CREAM))


def tendril(x, y, a, L, curl): 
    pts = [(x, y)]
    for i in range(16): a += curl * (.05 + .035 * i); x += math.cos(a) * L / 12 * (1 - i / 20); y += math.sin(a) * L / 12 * (1 - i / 20); pts.append((x, y))
    C.drawPath(smooth_path(pts, False), pen(TAUPE, 3.2)); C.drawCircle(x, y, 4.2, ink(INK))


# ---- the composition: one plant rising from the lower right, turning through the panel, with pale flowers between
C.translate(-128, -130); C.scale(1.27, 1.27)                      # large in scale: a single flower is as wide as a hand
ghost(232, 520, 66, .3); ghost(585, 152, 54, 1.1); ghost(905, 105, 62, .2, GRAY); ghost(120, 905, 58, .9, GRAY); ghost(640, 905, 60, .5); ghost(935, 690, 50, .1)
stem([(1010, 878), (890, 842), (770, 752), (660, 640), (560, 520)], 16); stem([(560, 520), (420, 345), (285, 292), (150, 300), (105, 328), (82, 374)], 11); stem([(355, 312), (300, 240), (250, 160)], 9)
stem([(885, 838), (795, 700), (760, 560), (800, 430), (842, 372)], 12); stem([(780, 762), (650, 742), (520, 760), (415, 800)], 12); stem([(560, 1010), (640, 965), (760, 930), (890, 845)], 10); stem([(540, 420), (585, 330), (640, 290)], 8)
stem([(-10, 690), (60, 690), (130, 720)], 8); stem([(842, 372), (890, 250), (980, 225)], 7)
for a in ((455, 390, -2.6, 62, 1), (700, 690, -1.9, 70, 1), (585, 748, 1.2, 66, -1), (205, 292, 1.7, 60, 1), (782, 640, .1, 58, 1), (690, 948, -1.3, 52, -1)): tendril(*a)
fan(236, 128, 142, -1.95, PALE, 7); fan(45, 392, 118, 2.75, BLUE, 7); fan(858, 335, 156, -1.05, PALE, 8, 2.5); fan(385, 812, 178, 2.75, BLUE, 9, 2.7); fan(545, 1018, 104, -2.6, PALE, 6); medallion(505, 455, 152, .2)
medallion(985, 985, 105, .7, .96, 9); medallion(35, 40, 92, .1, .96, 9)
for l in ((640, 292, -.95, 118, 34, .3), (628, 300, .35, 96, 28, -.3), (640, 742, 2.45, 112, 34, .35), (668, 742, -2.3, 118, 36, -.25), (778, 645, -.35, 112, 38, .3), (880, 832, -1.0, 128, 42, -.3), (900, 858, .75, 100, 34, .3), (762, 925, 1.0, 96, 36, .3), (110, 712, -.75, 104, 34, .35), (118, 722, .75, 118, 40, -.25), (290, 292, .75, 104, 32, .3), (410, 330, -1.15, 98, 30, -.3), (764, 570, 2.75, 96, 30, .3), (905, 250, -2.2, 88, 28, .3), (160, 300, -2.1, 86, 28, -.3), (1000, 440, 2.0, 120, 40, .2), (400, 985, 3.3, 110, 36, -.3), (240, 985, -1.9, 104, 34, .3), (395, 20, .7, 116, 38, .3), (720, 18, 1.9, 104, 34, -.3)): leaf(*l)
leaf(640, 612, 2.2, 78, 24, .3, eye=False); leaf(765, 500, -2.6, 72, 22, .3, eye=False); leaf(520, 762, -2.2, 72, 24, .3, eye=False)


# ---- printed on linen
def noise(sigma, seed): a = gaussian_filter(np.random.default_rng(seed).normal(size=(N, N)), sigma, mode="wrap"); return a / a.std()
def lin(a): return np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)
def srgb(a): a = np.clip(a, 0, 1); return np.where(a <= .0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - .055)
art = lin(np.asarray(surf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType))[..., :3] / 255.0); T = 500; y, x = np.mgrid[0:N, 0:N].astype(float)
u, v = (x + noise(9, 1) * .8) / N * T, (y + noise(9, 2) * .8) / N * T; i, j = np.floor(u).astype(int) % T, np.floor(v).astype(int) % T; r = np.random.default_rng(6)
slub = lambda seed: 1 + .20 * gaussian_filter(np.random.default_rng(seed).normal(size=(T, N)), (0, 40), mode="wrap") * 9
a, b = slub(7)[i, y.astype(int)], slub(8)[j, x.astype(int)]; tone_a, tone_b = r.normal(size=T)[i] * .035, r.normal(size=T)[j] * .035
hw, hf = np.sqrt(np.clip(1 - ((u % 1 - .5) / (.55 * np.clip(a, .6, 1.4))) ** 2, 0, 1)), np.sqrt(np.clip(1 - ((v % 1 - .5) / (.55 * np.clip(b, .6, 1.4))) ** 2, 0, 1))
up = gaussian_filter(((i + j) % 2) * 2.0 - 1, .9); zw, zf = hw * .8 + up * .5, hf * .8 - up * .5; z = np.maximum(zw, zf); k = 1 / (1 + np.exp(-(zw - zf) * 6)); fuzz = noise(.7, 12)
cloth = np.exp((tone_a * k + tone_b * (1 - k)) + .018 * fuzz) * (.86 + .14 * np.clip(z, 0, 1)); base = lin(np.array([int(LINEN[q:q + 2], 16) for q in (1, 3, 5)]) / 255)
soft_art = np.dstack([gaussian_filter(art[..., q], .8) for q in range(3)]); amount = np.clip(.93 + .05 * fuzz * .6 - .10 * (z < .35), 0, 1)[..., None]
out = base * (1 - (1 - soft_art) * amount) * cloth[..., None]
Image.fromarray((srgb(out) * 255 + .5).astype(np.uint8)).save(HERE / "color.jpg", quality=92, subsampling=0)
px = SIZE / N; h = gaussian_filter(z + .06 * fuzz, .6) * .00022; gx, gy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2 / px, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2 / px; n = np.dstack([-gx, gy, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
Image.fromarray(((n * .5 + .5) * 255 + .5).astype(np.uint8)).save(HERE / "normal.jpg", quality=92, subsampling=0); Image.fromarray((np.clip(.90 - .05 * z + .02 * fuzz, 0, 1) * 255).astype(np.uint8)).save(HERE / "roughness.jpg", quality=88)
