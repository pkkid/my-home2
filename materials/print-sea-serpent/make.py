"""Paints the picture of the desk mat in the office: a sea serpent and a sailing ship, dark slate at the left. Our own picture, in the colors and mood of the real mat.

    uv run --with skia-python --with numpy --with scipy --with pillow materials/print-sea-serpent/make.py
"""
import math, pathlib
import numpy as np, skia
from PIL import Image
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree

OUT = pathlib.Path(__file__).parent; S = 4; W, H = 800 * S, 300 * S      # painted at 4 dots per millimeter, saved at 2
U, V = np.meshgrid((np.arange(W) + .5) / S, (np.arange(H) + .5) / S); rgb = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float) / 255
step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1)); rng = np.random.default_rng(11)


def noise(size, seed, octaves=6, stretch=1.0, gain=.55, ridge=False):
    """Soft clouds of noise from 0 to 1. size is the largest lump in millimeters."""
    r = np.random.default_rng(seed); out = np.zeros((H // 2, W // 2)); a = 1
    for k in range(octaves):
        s = size * S / 2 / 2 ** k / 2.5
        if s < .4: break
        n = gaussian_filter(r.standard_normal(out.shape), (s, s * stretch), mode="wrap"); n /= n.std(); out += a * ((1 - np.abs(n)) if ridge else n); a *= gain
    out = (out - out.mean()) / out.std(); return np.asarray(Image.fromarray((np.clip(out * .2 + .5, 0, 1)).astype(np.float32)).resize((W, H), Image.BICUBIC))


def ramp(t, *stops):
    p = [a for a, _ in stops]; c = np.array([rgb(b) for _, b in stops]); return np.stack([np.interp(t, p, c[:, k]) for k in range(3)], -1)


def over(img, color, a): return img * (1 - a[..., None]) + color * a[..., None]


def drawn(paint):
    """What a function draws on an empty canvas in millimeters, as colors and coverage."""
    s = skia.Surface(W, H); c = s.getCanvas(); c.clear(0); c.scale(S, S); paint(c); a = s.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType).astype(float) / 255; return a[..., :3], a[..., 3]


def path(points, closed=True, soft=True):
    """A smooth outline through points. Points given as ("c", x, y) are corners."""
    p = skia.Path(); q = [(a[1], a[2], True) if a[0] == "c" else (a[0], a[1], False) for a in points]; n = len(q); p.moveTo(*q[0][:2])
    for i in range(n if closed else n - 1):
        a, b, c, d = q[(i - 1) % n] if closed or i else q[0], q[i], q[(i + 1) % n], q[(i + 2) % n] if closed or i < n - 2 else q[n - 1]; k = 1 / 6 if soft else 0
        u = b[:2] if b[2] else (b[0] + (c[0] - a[0]) * k, b[1] + (c[1] - a[1]) * k); v = c[:2] if c[2] else (c[0] - (d[0] - b[0]) * k, c[1] - (d[1] - b[1]) * k); p.cubicTo(*u, *v, *c[:2])
    if closed: p.close()
    return p


def ink(color, a=1.0, width=None, blur=0, shade=None):
    k = skia.Paint(AntiAlias=True, Color4f=skia.Color4f(*rgb(color), a))
    if width: k.setStyle(skia.Paint.kStroke_Style); k.setStrokeWidth(width); k.setStrokeCap(skia.Paint.kRound_Cap)
    if blur: k.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    if shade: (x0, y0, c0), (x1, y1, c1) = shade; k.setShader(skia.GradientShader.MakeLinear([skia.Point(x0, y0), skia.Point(x1, y1)], [skia.Color4f(*rgb(c), a).toColor() for c in (c0, c1)]))
    return k


# ---------------------------------------------------------------- sky, crags, sea
cloud = noise(150, 1, 7, 1.7, .56); puff = noise(60, 2, 6, 1.3, .55); fine = noise(4, 3, 4); grit = noise(40, 4, 8, 1, .8)
img = ramp(V / 215, (0, "#1c6bb0"), (.45, "#4b9dd0"), (.8, "#9fd0e4"), (1, "#d7ecef")); k = step(.44, .64, cloud * .62 + puff * .38 + .10 * step(60, 190, V)); lit = np.clip(.72 + 2.6 * (np.roll(cloud * .6 + puff * .4, (9 * S // 4, 9 * S // 4), (0, 1)) - (cloud * .6 + puff * .4)), .35, 1)
img = over(img, ramp(lit, (.35, "#7fa9c4"), (.7, "#cfe2ea"), (1, "#fbfbf7")), k * .93)
sun = np.exp(-((U - 560) ** 2 + (V - 30) ** 2) / 2 / 95 ** 2); img = 1 - (1 - img) * (1 - .35 * sun[..., None] * rgb("#fff1cf"))
ridge = noise(46, 5, 7, 1, .6, True); rough = noise(20, 6, 6, .7, .65)
for (x, w, top, near) in ((735, 60, 60, .25), (560, 85, 84, .35), (500, 42, 120, .6), (612, 50, 104, .7), (785, 46, 118, .75)):      # rocks in the sea, the far ones paler
    prof = np.interp(U[0], [x - w, x - w * .55, x - w * .2, x, x + w * .22, x + w * .6, x + w], [215, 178, top + 24, top, top + 34, 172, 215]); jag = np.repeat(gaussian_filter(np.random.default_rng(int(x)).standard_normal(W), 5 * S), H).reshape(W, H).T[0]; jag = jag / jag.std() * 5 + gaussian_filter(np.random.default_rng(int(x) + 1).standard_normal(W), S) * 3.4
    edge = prof + jag; a = step(-.5, .5, (V - edge)) * (V < 222); slope = (np.roll(ridge, 5 * S // 2, 1) - ridge) * 7 + (np.roll(rough, S, 1) - rough) * 5; t = np.clip(.5 + slope - (U - x) / w * .30, 0, 1)
    c = ramp(t, (0, "#10384a"), (.45, "#2f7487"), (.75, "#74aeb2"), (1, "#d3e8df")); green = step(.52, .68, puff) * step(.45, .8, t) * near; c = over(c, rgb("#5f9a56"), green * .7); mist = step(150, 215, V) * .55 + (1 - near) * .45; a = np.clip(a, 0, 1); img = over(img, over(c, rgb("#bfdde2"), np.clip(mist, 0, .85)), a)
line = 208 + 5 * np.sin(U / 34) + 3 * np.sin(U / 13 + 1) + 4 * np.sin(U / 90 + 2); swell = noise(30, 7, 6, 5, .62)
back = V > 201; t = np.clip(.45 + (swell - .5) * 2.6, 0, 1); img = np.where(back[..., None], ramp(t, (0, "#0d4a66"), (.5, "#2b8ba3"), (.85, "#8fd0d6"), (1, "#eef8f6")), img)

# ---------------------------------------------------------------- the serpent: a tube along a curve, shaded like a round body
P = np.array([(432, 66, 13), (410, 48, 15), (380, 46, 17.5), (354, 68, 20), (347, 104, 22.5), (360, 140, 24.5), (392, 172, 26), (430, 206, 26), (462, 236, 25), (487, 214, 24), (501, 172, 22.5), (524, 149, 21), (548, 166, 20), (560, 206, 18.5), (580, 238, 17), (600, 214, 15), (612, 186, 13.5), (628, 184, 12), (640, 210, 11), (662, 246, 10), (700, 252, 8.5), (735, 226, 6.5), (752, 186, 4.6), (744, 150, 3), (724, 128, 1.6)], float)
s = np.r_[0, np.cumsum(np.hypot(*np.diff(P[:, :2], axis=0).T))]; curve = CubicSpline(s, P); q = np.linspace(0, s[-1], 5000); C = curve(q); T = curve(q, 1)[:, :2]; T /= np.linalg.norm(T, axis=1)[:, None]


def body(shift=(0, 0)):
    xy = np.stack([U, V], -1).reshape(-1, 2) - shift; tree = cKDTree(C[:, :2]); d, i = tree.query(xy, distance_upper_bound=30); ok = np.isfinite(d); i = np.where(ok, i, 0); r = C[i, 2]; e = xy - C[i, :2]; side = T[i, 0] * e[:, 1] - T[i, 1] * e[:, 0]; g = lambda a: a.reshape(H, W)
    return g(np.where(ok, d, 99)), g(np.where(ok, side, 0)), g(r), g(q[i]), g(T[i, 0]), g(T[i, 1])


d, side, r, along, tx, ty = body(); TWIST = s[8]; side = np.where(along < TWIST, -side, side)      # the back of the neck is outside, that of the loops on top. It turns over under water
m = np.clip(side / r, -1, 1); mask = step(.5 / S, -.5 / S, d - r) * (d < 90);                         # side < 0 is the back, > 0 the belly
nz = np.sqrt(np.clip(1 - m * m, 0, 1)); flip = np.where(along < TWIST, -1, 1); nx, ny = -ty * m * flip, tx * m * flip; light = np.clip(nx * -.30 + ny * -.70 + nz * .62, 0, 1)
size = r * .30; row = along / 5.2; col = m * 4.6; f = np.abs(((col + .5 * (np.floor(row) % 2)) % 1) - .5) * 2; g = row % 1; scale = np.clip(1 - np.hypot(f, (1 - g) * 1.05), 0, 1) ** .55
plates = step(.34, .46, m); crease = step(.0, .16, np.abs((along / 6.5) % 1 - .5) * 2)
tone = light * (.60 + .55 * scale * (1 - plates)) * (.80 + .35 * fine) + .10 * (rough - .5); skin = ramp(tone, (0, "#04202f"), (.25, "#0c4a68"), (.5, "#1f86a6"), (.75, "#66bfcf"), (1, "#dff5f3")); under = ramp(light * (.55 + .45 * crease) * 1.1, (0, "#0b2f40"), (.35, "#3f7f8c"), (.7, "#a3cfca"), (1, "#f1f6e6")); skin = skin * (1 - plates[..., None]) + under * plates[..., None]; skin = over(skin, rgb("#bfe9f0"), np.clip(1 - nz * 2.2, 0, 1) * (m < 0) * .45)


def fins(c):
    for a in np.arange(14, s[-1] - 30, 6.4):                    # spines along the back, webbed
        k = int(a / s[-1] * 4999); (x, y, w), (ux, uy) = C[k], T[k]; n = (uy, -ux) if a > TWIST else (-uy, ux); long = (9 + 7 * math.sin(a * .019) ** 2) * min(1, w / 14) + 2; bx, by = x + n[0] * w * .90, y + n[1] * w * .90; tip = (bx + n[0] * long + ux * long * .75, by + n[1] * long + uy * long * .75)
        c.drawPath(path([("c", bx - ux * 5, by - uy * 5), (bx + n[0] * long * .5, by + n[1] * long * .5), ("c", *tip), (bx + ux * 7 + n[0] * long * .22, by + uy * 7 + n[1] * long * .22), ("c", bx + ux * 7, by + uy * 7)]), ink("#000000", 1, shade=((bx, by, "#0d4660"), (*tip, "#9fdbe2")))); c.drawPath(path([(bx, by), tip], False), ink("#e8fbfa", .55, .5))
    x, y = P[-1, :2]                                             # a leaf shaped fluke at the end of the tail
    for e in (-1, 1): c.drawPath(path([("c", x + 2, y + 4), (x - 14 + 13 * e, y - 14 - 5 * e), ("c", x - 32 + 20 * e, y - 26 - 10 * e), (x - 16 + 1 * e, y - 13), ("c", x - 1, y)]), ink("#000000", 1, shade=((x, y, "#14607c"), (x - 30, y - 30, "#a5dfe6"))))


def head(c):
    c.save(); c.translate(428, 62); c.rotate(16); c.scale(1.16, 1.16)
    for (x0, y0, x1, y1, x2, y2, w) in ((-4, -11, -22, -26, -44, -27, 4.2), (-9, -7, -26, -14, -43, -10, 3.2), (4, -12, -8, -27, -25, -35, 3.2)):      # horns swept back
        c.drawPath(path([("c", x0 - w, y0 + w * .4), (x1 - w * .5, y1 + w * .6), ("c", x2, y2), (x1 + w * .5, y1 - w * .5), ("c", x0 + w, y0 - w * .4)]), ink("#000000", 1, shade=((x0, y0, "#1b4f60"), (x2, y2, "#e9f1df")))); c.drawPath(path([(x0, y0 - 1), (x1, y1 - 1), (x2, y2)], False), ink("#ffffff", .5, .5))
    for k in range(4): a = 150 + k * 22; x, y = math.cos(math.radians(a)) * 27, math.sin(math.radians(a)) * 27; c.drawPath(path([("c", -6, 8), ("c", -6 + x, 9 + y * .95), ("c", -2 + x * .3, 12 + y * .55)]), ink("#000000", .95, shade=((-6, 8, "#0c3f57"), (x, 9 + y, "#8fd3dc"))))
    c.drawPath(path([(-6, 2), (12, 1), (32, 6), ("c", 50, 10), (36, 17), (20, 21), (4, 18)]), ink("#3a0c14")); c.drawPath(path([(6, 14), (20, 13), (33, 17), ("c", 41, 14), (34, 20), (18, 20)]), ink("#b2424a"))      # mouth and tongue
    c.drawPath(path([(-12, 4), (-2, 13), (10, 20), (26, 25), ("c", 47, 25), (40, 31), (24, 33), (6, 29), (-8, 20), (-16, 10)]), ink("#000000", 1, shade=((0, 14, "#2c8aa6"), (10, 34, "#062a3c"))))      # lower jaw
    c.drawPath(path([(-16, 6), (-14, -8), (-2, -14), (10, -14), (22, -9), (38, -7), (52, -2), ("c", 57, 6), (48, 9), (34, 7), (18, 5), (2, 7)]), ink("#000000", 1, shade=((0, -14, "#8fd8e2"), (6, 9, "#0b425c"))))      # skull and snout
    for k in range(10): x = 53 - k * 4.1; y = 6.5 - k * .1; h = (7.5, 4, 5, 3.4, 4.4, 3, 3.6, 2.6, 3, 2.2)[k]; c.drawPath(path([("c", x - 1.4, y), ("c", x - .6, y + h), ("c", x + 1.2, y)]), ink("#f4f2df"))
    for k in range(9): x = 44 - k * 4.1; y = 25.4 - k * .55 - (k > 5) * (k - 5) * 1.1; h = (6.5, 3.6, 4.6, 3, 4, 2.8, 3, 2.2, 2)[k]; c.drawPath(path([("c", x - 1.3, y), ("c", x + .8, y - h), ("c", x + 1.3, y)]), ink("#f4f2df"))
    c.drawPath(path([(-2, -9), (10, -10), (20, -5)], False), ink("#e6fbfb", .7, 1.3)); c.drawPath(path([(20, -6), (38, -4), (51, 0)], False), ink("#e6fbfb", .55, .9)); c.drawPath(path([(8, -4), (16, -6), ("c", 21, -2.4), (14, -1.6)]), ink("#041a26")); c.drawCircle(14.6, -3.4, 1.7, ink("#ffd75a")); c.drawOval(skia.Rect(14.2, -5, 15.1, -1.9), ink("#120400")); c.drawPath(path([(5, -6.4), (14, -8.8), (23, -4)], False), ink("#0a3447", 1, 1.8)); c.drawOval(skia.Rect(47.5, -1.4, 50.6, .4), ink("#041a26"))
    for k in range(26): x, y = rng.uniform(-13, 40), rng.uniform(-9, 3); c.drawPath(path([(x - 1.4, y), (x, y - .8), (x + 1.4, y)], False), ink("#0a3a50" if k % 2 else "#c6eef2", .35, .45))
    for k in range(18): x, y = rng.uniform(8, 34), rng.uniform(26, 29); c.drawPath(path([(x - 1.3, y), (x, y + .8), (x + 1.3, y)], False), ink("#8fd3dc", .35, .45))
    c.restore()


def put(img, layer, keep=1.0):
    c, a = layer; return img * (1 - (a * keep)[..., None]) + c * np.asarray(keep)[..., None] if np.ndim(keep) else img * (1 - a[..., None]) + c      # skia colors come multiplied with their coverage


img = put(img, drawn(fins)); img = over(img, skin, mask); img = put(img, drawn(head))


# ---------------------------------------------------------------- the ship
def ship(c):
    c.save(); c.translate(668, 209); c.rotate(-5); c.scale(1.12, 1.12); wood = lambda a, b: ink("#000000", 1, shade=((0, a, "#a8713f"), (0, b, "#2a1509")))
    c.drawPath(path([("c", -40, -15), (-22, -10), (6, -9), (30, -12), ("c", 45, -17), (39, -5), (30, 5), (0, 8), (-28, 6), (-37, -4)]), wood(-16, 8))
    for k in range(4): y = -8 + k * 3.4; c.drawPath(path([(-37 + k * 2, y - 3), (0, y + 1), (37 - k * 2, y - 4)], False), ink("#2a1509" if k % 2 else "#d9a566", .7, .6))
    for k in range(7): c.drawRect(skia.Rect.MakeXYWH(-26 + k * 8, -4.4, 2.6, 2.2), ink("#140a04"))
    c.drawPath(path([("c", -40, -15), ("c", -41, -23), ("c", -25, -19), ("c", -24, -11)]), wood(-23, -8)); c.drawPath(path([(43, -17), (68, -28)], False), ink("#4a2a14", 1, 1.4))
    masts = ((-20, 66, .84), (4, 80, 1.0), (27, 68, .86))
    for x, h, w in masts: c.drawPath(path([(x, -10), (x + 1, -h - 8)], False), ink("#4a2a14", 1, 1.5))
    for x, h, w in masts:
        for k, (y0, y1, half) in enumerate(((-16, -37, 13), (-39, -57, 11), (-59, -74, 8.5))):
            y0, y1 = y0 * h / 80, y1 * h / 80; b = half * w; bulge = 5.5 * w; c.drawPath(path([("c", x - b * .92, y1), (x, y1 + .8), ("c", x + b * .92, y1), (x + b + bulge * .7, (y0 + y1) / 2), ("c", x + b, y0), (x + bulge * .4, y0 - 3.2), ("c", x - b, y0), (x - b + bulge, (y0 + y1) / 2)]), ink("#000000", 1, shade=((x - b, y0, "#8d9aa0"), (x + b, y1, "#fdf8ea"))))
            for q in (-.45, 0, .45): c.drawPath(path([(x + q * b, y1 + .6), (x + q * b + bulge * .55, (y0 + y1) / 2), (x + q * b + bulge * .2, y0 - 2.4)], False), ink("#6b7a82", .5, .4))
            c.drawPath(path([(x - b, y1), (x + b, y1)], False), ink("#3a2110", 1, .9))
        c.drawPath(path([("c", x + 1, -h - 8), (x - 6, -h - 10), ("c", x - 13, -h - 6.5), (x - 6, -h - 7), ("c", x + 1, -h - 5)]), ink("#c42a2a"))
    for a, b in (((29, -60), (66, -28)), ((29, -44), (56, -23))): c.drawPath(path([("c", *a), ((a[0] + b[0]) / 2 + 2, (a[1] + b[1]) / 2 + 4), ("c", *b), ((a[0] + b[0]) / 2 - 5, (a[1] + b[1]) / 2 + 9), ("c", a[0] + 1, a[1] + 26)]), ink("#000000", 1, shade=((*a, "#fdf8ea"), (*b, "#9fb0b6"))))
    for x, h, w in masts:
        for e in (-1, 1): c.drawPath(path([(x, -h), (x + e * 13, -11)], False), ink("#20140c", .6, .35)); c.drawPath(path([(x, -h * .7), (x + e * 9, -11)], False), ink("#20140c", .6, .35))
    c.restore()


img = put(img, drawn(ship))
def birds(c):
    for x, y, z in ((470, 40, 5), (486, 52, 3.4), (604, 58, 4.6), (590, 44, 3), (706, 46, 3.8), (770, 88, 3)): c.drawPath(path([(x - z, y - z * .35), (x - z * .4, y - z * .5), ("c", x, y), (x + z * .45, y - z * .55), (x + z, y - z * .2)], False), ink("#f6fafa", .95, .8))
img = put(img, drawn(birds))

# ---------------------------------------------------------------- the water in front, cut open
deep = np.clip((V - line) / (300 - line), 0, 1); inside = step(-.4, .4, V - line); rays = step(.5, .8, noise(24, 8, 4, .4)) * np.clip(1 - deep * 1.2, 0, 1); water = ramp(deep, (0, "#3fb7c4"), (.12, "#1b8aa2"), (.45, "#0b526f"), (1, "#04202f")); water = water + (rays * .10)[..., None] * rgb("#a6f0ee"); water *= (.86 + .28 * noise(40, 9, 5, 3))[..., None]
ghost = np.clip(.62 - deep * .55, .06, 1); img = np.where((inside > 0)[..., None], img * (1 - (inside * (1 - ghost * mask * .9 - (1 - mask) * .10))[..., None]) + water * (inside * (1 - ghost * mask * .9 - (1 - mask) * .10))[..., None], img)
h = V - line; foamy = noise(9, 10, 5, 2.2, .7); crest = np.exp(-(h / 2.2) ** 2) * step(.42, .56, foamy) + np.exp(-(h / 6) ** 2) * step(.60, .72, foamy) * .8 + np.exp(-(h / .8) ** 2) * .8
near = np.zeros_like(U)
for x, w in ((432, 40), (488, 34), (560, 30), (600, 24), (640, 20), (735, 16), (628, 22), (700, 34)): near = np.maximum(near, np.exp(-((U - x) / w) ** 2))      # it boils where the body goes in, and at the bow
spray = near * np.exp(-((h + 5) / 8) ** 2) * step(.52, .70, foamy * .5 + fine * .2 + noise(2.5, 22, 3) * .3) * .8 + near * np.exp(-((h + 14) / 9) ** 2) * step(.76, .84, noise(1.5, 12, 2)) * .7; img = over(img, rgb("#f3fbfa"), np.clip(crest * .85 + spray, 0, 1))
bub = noise(3, 13, 2); img = over(img, rgb("#c8f2f2"), step(.78, .84, bub) * near * np.exp(-((h - 14) / 14) ** 2) * .7)

# ---------------------------------------------------------------- dark slate at the left, breaking up toward the picture
crack = noise(60, 14, 7, 1, .7, True); slate = ramp(np.clip(.40 + (grit - .5) * .55 + (np.roll(crack, S, 0) - crack) * 1.7 + .5 * step(.80, .92, noise(7, 21, 5, .4, .7)) * (fine - .2), 0, 1), (0, "#14151c"), (.5, "#2a2c37"), (.8, "#434654"), (1, "#7d8090")); rim = 300 + 26 * np.sin(V / 46 + .6) + (puff - .5) * 95 + (rough - .5) * 40; a = step(5, -5, U - rim); img = img * (1 - .55 * step(60, 0, U - rim) * (1 - a))[..., None]; img = over(img, slate, a)
img = np.clip(img * (.96 + .08 * fine[..., None]), 0, 1) ** 1.04; vign = 1 - .22 * np.clip(np.maximum(np.abs(U / 400 - 1) ** 6, np.abs(V / 150 - 1) ** 6), 0, 1); img *= vign[..., None]
Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).resize((1600, 600), Image.LANCZOS).save(OUT / "color.jpg", quality=92)
