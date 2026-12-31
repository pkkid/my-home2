"""The rug of the great room, an original drawing after the real one: worn cream ground, two blue gray borders, a wide band of leaf sprays, and scrolling stems with
large flowers in the middle. 2.44 x 3.05 m (x, y). uv run -q --with numpy --with scipy --with pillow materials/rug-great-room-floral/make.py"""
import pathlib, json, math, random, numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter
H = pathlib.Path(__file__).parent; W, L = 2.44, 3.05; P = 1340; w, h = round(W * P), round(L * P); im = Image.new("L", (w, h), 0); d = ImageDraw.Draw(im); R = random.Random(11); px = lambda v: v * P
def poly(p, f): d.polygon([(px(x), px(y)) for x, y in p], fill=f)
def line(p, f, t): d.line([(px(x), px(y)) for x, y in p], fill=f, width=max(1, round(px(t))), joint="curve")
def curve(pts, n=16):
    P_ = [np.array(q, float) for q in pts]; out = []
    for k in range(len(P_) - 1):
        a, b, c, e = P_[max(k - 1, 0)], P_[k], P_[k + 1], P_[min(k + 2, len(P_) - 1)]
        out += [.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - e) * t * t + (3 * b - a - 3 * c + e) * t ** 3) for t in np.linspace(0, 1, n, endpoint=False)]
    return out + [P_[-1]]
def leaf(at, a, l, ww, tone=150, teeth=0, hollow=False, bend=0.0):
    t = np.linspace(0, 1, 30); q = np.sin(np.pi * t ** .75) ** .85 * ww / 2; q = q * (1 - .35 * abs(np.sin(t * teeth * math.pi))) if teeth else q; mid = np.stack([t * l, bend * l * np.sin(t * math.pi)], 1); u, v = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)]); to = lambda m: np.array(at) + u * m[0] + v * m[1]
    A, B = [to((m[0], m[1] + k)) for m, k in zip(mid, q)], [to((m[0], m[1] - k)) for m, k in zip(mid, q)]; ring = A + B[::-1]
    if hollow:
        poly(ring, 26); line(ring + ring[:1], 225, .0032)
        for f in (.30, -.30, .62, -.62): line([to((m[0], m[1] + k * f)) for m, k in list(zip(mid, q))[3:25]], 120, .0016)
    else: poly(ring, tone); line([to(m) for m in mid[:28]], 28, .0022); [line([to(mid[k]), to((mid[k][0] + l * .09, mid[k][1] + s * q[k] * .75))], 40, .0014) for k in range(5, 25, 4) for s in (-1, 1)]
def stem(pts, t=.006): c = curve(pts); line(c, 215, t); return c
def bloom(at, a, r, petals=7):
    for k, f in ((petals + 2, 1.0), (petals, .74), (5, .46)):
        for i in range(k): b = a + (i - (k - 1) / 2) * 2.9 / k; leaf(at, b, r * f * (1.05 - .18 * abs(i - (k - 1) / 2) / k * 2), r * f * .52, hollow=True, bend=.05 * (1 if i % 2 else -1))
    leaf(at, a, r * .24, r * .16, 210); [leaf(at, a + math.pi + s * .7, r * .34, r * .13, 190) for s in (-1, 0, 1)]
def daisy(at, r, tone=205):
    for i in range(5): a = i * 2 * math.pi / 5 + r * 90; leaf(at, a, r, r * .75, tone)
    x, y = px(at[0]), px(at[1]); q = px(r * .22); d.ellipse((x - q, y - q, x + q, y + q), fill=20)
def frame(i0, i1, f): d.rectangle((px(i0), px(i0), w - px(i0), h - px(i0)), fill=f); d.rectangle((px(i1), px(i1), w - px(i1), h - px(i1)), fill=0)
def along(inset, step):
    """Points along a rectangle that far from the edge, with the direction of travel."""
    c = [(inset, inset), (W - inset, inset), (W - inset, L - inset), (inset, L - inset)]
    for a, b in zip(c, c[1:] + c[:1]):
        n = max(1, round(math.dist(a, b) / step)); g = math.atan2(b[1] - a[1], b[0] - a[0])
        for k in range(n): t = (k + .5) / n; yield a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, g, k
# borders, from the outside in
frame(.020, .115, 128); frame(.480, .575, 128)
for i in (.012, .124, .470, .584): d.rectangle((px(i), px(i), w - px(i), h - px(i)), outline=215, width=round(px(.004)))
for ins in (.0675, .5275):
    for x, y, g, k in along(ins, .105): daisy((x, y), .030, 22 if k % 2 else 235); [leaf((x + math.cos(g) * .052, y + math.sin(g) * .052), g + s * 1.4, .034, .014, 235) for s in (-1, 1)]
# the wide band: one wavy branch with leaves on both sides
for x, y, g, k in along(.297, .30):
    s = 1 if k % 2 else -1; u, v = np.array([math.cos(g), math.sin(g)]), np.array([-math.sin(g), math.cos(g)]); o = np.array([x, y]); c = stem([o - u * .150 - v * s * .085, o - u * .05 - v * s * .03, o + u * .06 + v * s * .06, o + u * .165 + v * s * .100], .0042)
    for j in range(4, len(c) - 2, 6):
        e = c[j + 1] - c[j]; a = math.atan2(e[1], e[0]); q = -1 if (j // 6) % 2 else 1; leaf(c[j], a + q * .85, .098 + .02 * R.random(), .040, R.choice((120, 150, 175)), bend=.08 * q)
    leaf(c[-1], g + s * .4, .09, .036, 150); daisy(tuple(o - u * .10 + v * s * .10), .032, 170)
# the middle, mirrored around its center
def half(f):
    def m(p): return (W - p[0], L - p[1]) if f else p
    fa = lambda a: a + math.pi if f else a
    for pts in ([(1.22, 1.50), (1.02, 1.30), (1.10, 1.02), (1.40, .95), (1.62, 1.12), (1.52, 1.34)], [(1.10, 1.02), (.92, .92), (.80, .75)], [(1.40, .95), (1.50, .80), (1.70, .72)], [(1.02, 1.30), (.82, 1.36), (.72, 1.20), (.80, 1.05)], [(1.62, 1.12), (1.76, 1.24), (1.74, 1.42)], [(1.22, 1.5), (1.40, 1.46), (1.50, 1.56)], [(.82, 1.36), (.74, 1.46), (.70, 1.56)]):
        c = stem([m(p) for p in pts], .0068)
        for j in range(7, len(c) - 4, 11): e = c[j + 1] - c[j]; q = 1 if (j // 11) % 2 else -1; leaf(c[j], math.atan2(e[1], e[0]) + q * .95, .095, .042, R.choice((130, 160, 190)), bend=.1 * q)
    bloom(m((1.22, .84)), fa(-math.pi / 2), .215, 7); bloom(m((1.50, 1.33)), fa(2.5), .17, 6); bloom(m((.80, 1.06)), fa(-1.2), .15, 5)
    for p, a, l in (((.80, .75), -2.4, .17), ((.80, .75), -1.6, .16), ((1.70, .72), -.7, .17), ((1.70, .72), .1, .15), ((1.05, 1.16), 2.6, .18), ((1.62, 1.12), -.4, .17), ((1.40, .95), .5, .15), ((.72, 1.20), 3.0, .14), ((1.74, 1.42), 1.3, .15)): leaf(m(p), fa(a), l, l * .62, R.choice((165, 190)), teeth=5)
    for p in ((.70, .66), (.95, .66), (1.45, .67), (1.76, .92), (1.22, 1.20), (.68, .92), (1.66, 1.50), (.95, 1.50), (1.30, 1.14), (1.38, 1.28), (1.02, .78)): daisy(m(p), .036 + .008 * R.random(), R.choice((150, 200)))
half(0); half(1)
S = (1640, 2050); a = np.asarray(im.resize(S, Image.LANCZOS), float) / 255
def noise(s, k): q = gaussian_filter(np.random.default_rng(k).normal(size=a.shape), s); return q / q.std()
wear = np.clip(.80 + .16 * noise(50, 1) + .14 * noise(9, 2) + .16 * noise((.6, 3), 3) + .10 * noise(1, 4), .12, 1); a = a * wear; tone = np.clip(.5 + .22 * noise(90, 5), 0, 1)[..., None]
rgb = lambda s: np.array([int(s[i:i + 2], 16) for i in (1, 3, 5)], float); ground = rgb("#cbc8c3") * (1 + .018 * noise(40, 6) + .022 * noise(1, 7) + .012 * noise((.5, 4), 8))[..., None]; veil = np.clip(.055 + .05 * noise(60, 9) + .04 * noise(12, 10), 0, .25)[..., None]; ink = rgb("#33485a") * tone + rgb("#434f59") * (1 - tone); c = ground * (1 - veil) + rgb("#8fa0aa") * veil; k = a[..., None] ** .72; c = c * (1 - k) + ink * k
Image.fromarray(np.clip(c, 0, 255).astype(np.uint8)).save(H / "color.jpg", quality=92, subsampling=0); y, x = np.mgrid[0:S[1], 0:S[0]]; z = .5 * np.sin(y * math.pi / 1.7) + .5 * noise(.8, 12) - .5 * a; e = 2.44 / S[0]; z = gaussian_filter(z, .5) * .00030; gx, gy = np.gradient(z, axis=1) / e, np.gradient(z, axis=0) / e; q = np.dstack([-gx, gy, np.ones_like(z)]); q /= np.linalg.norm(q, axis=2, keepdims=True); Image.fromarray(((q * .5 + .5) * 255 + .5).astype(np.uint8)).save(H / "normal.jpg", quality=90, subsampling=0)
json.dump(dict(id="rug-great-room-floral", note="Original drawing in the manner of the real rug, made by make.py", source="made for this project", license="Original work", size_m=[W, L], texels_per_m=672, roughness=.95, sheen=.15, sheen_color="#d8d8d4", sheen_roughness=.6, files=dict(color="color.jpg", normal="normal.jpg")), open(H / "material.json", "w"), indent=2)
