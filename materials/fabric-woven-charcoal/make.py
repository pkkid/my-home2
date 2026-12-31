"""Draws the cloths of the office: the charcoal sofa cloth, the windowpane fleece, the striped crochet throw, and a floral print.

    uv run -q --with pillow --with numpy --with scipy materials/fabric-woven-charcoal/make.py [id ...]

Every cloth is drawn thread by thread or stitch by stitch. The floral is an original design in the style, colors, and scale of the real one."""
import json, math, pathlib, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter

ROOT = pathlib.Path(__file__).resolve().parents[1]; WANT = sys.argv[1:]
lin = lambda h: (lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4))(np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255)
srgb = lambda a: (lambda a: np.where(a <= .0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - .055))(np.clip(a, 0, 1))
def noise(shape, sigma, seed): a = gaussian_filter(np.random.default_rng(seed).normal(size=shape), sigma, mode="wrap"); return a / a.std()


def save(mid, color, height, size, about, depth=1.0, mean=None, **spec):
    """color: linear RGB. height: in meters."""
    d = ROOT / mid; d.mkdir(exist_ok=True); h, w = height.shape
    if mean: color = color * lin(mean) / color.mean((0, 1))
    Image.fromarray((srgb(color) * 255 + .5).astype(np.uint8)).save(d / "color.jpg", quality=92, subsampling=0)
    px, py = size[0] / w, size[1] / h; gx, gy = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) / 2 / px, (np.roll(height, -1, 0) - np.roll(height, 1, 0)) / 2 / py
    n = np.dstack([-gx * depth, gy * depth, np.ones_like(gx)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    Image.fromarray(((n * .5 + .5) * 255 + .5).astype(np.uint8)).save(d / "normal.jpg", quality=92, subsampling=0)
    (d / "material.json").write_text(json.dumps({"id": mid, "about": about, "source": "drawn by materials/fabric-woven-charcoal/make.py", "license": "made for this project", "size_m": size, "texels_per_m": round(w / size[0]), **spec, "files": {"color": "color.jpg", "normal": "normal.jpg"}}, indent=2) + "\n"); print(mid)


def charcoal():
    """Heathered plain weave: near-black and brown-gray yarn with lighter slubs, a little more of them running across."""
    N, S, T = 2048, .36, 330; y, x = np.mgrid[0:N, 0:N].astype(float); wob = noise((N, N), 12, 1) * .9 + noise((N, N), 3, 2) * .3; wob2 = noise((N, N), 12, 3) * .9 + noise((N, N), 3, 4) * .3
    pal = np.array([lin(h) for h in ("#3a3634", "#4a4643", "#5d5751", "#2c2a2a", "#6a635d", "#464140")])
    def threads(seed, chance):
        r = np.random.default_rng(seed); a, b, c = r.choice([0, 1, 5], T), r.choice(6, T, p=chance), r.choice([2, 3, 4], T); d, e = noise((T, N), (0, 26), seed + 1), noise((T, N), (0, 12), seed + 6); k, q = 1 / (1 + np.exp(-(d - .3) * 5))[..., None], 1 / (1 + np.exp(-(e - 1.3) * 6))[..., None]
        return ((pal[a][:, None] * (1 - k) + pal[b][:, None] * k) * (1 - q) + pal[c][:, None] * q) * np.exp(.13 * noise((T, N), (0, 6), seed + 3) + .06 * r.normal(size=(T, 1)))[..., None], 1 + .18 * noise((T, N), (0, 34), seed + 4)
    A, sa = threads(10, [.26, .24, .13, .22, .04, .11]); B, sb = threads(20, [.18, .24, .20, .14, .11, .13]); u, v = (x + wob) / N * T, (y + wob2) / N * T; i, j = np.floor(u).astype(int) % T, np.floor(v).astype(int) % T; xi, yi = x.astype(int), y.astype(int)
    ha = np.sqrt(np.clip(1 - ((u % 1 - .5) / (.55 * np.clip(sa[i, yi], .6, 1.4))) ** 2, 0, 1)); hb = np.sqrt(np.clip(1 - ((v % 1 - .5) / (.55 * np.clip(sb[j, xi], .6, 1.4))) ** 2, 0, 1))
    up = gaussian_filter((((i + j) % 2) * 2. - 1), 1.3, mode="wrap") * 1.3; za, zb = ha * .7 + up * .7, hb * .7 - up * .7; k = 1 / (1 + np.exp(-(za - zb) * 5)); h = np.maximum(za, zb)
    fuzz = gaussian_filter(np.random.default_rng(5).normal(size=(N, N)), 1, mode="wrap"); fuzz /= fuzz.std(); c = A[i, yi] * k[..., None] + B[j, xi] * (1 - k[..., None])
    c = c * (.62 + .38 * np.clip(h, 0, 1))[..., None] * np.exp(.09 * fuzz + .05 * noise((N, N), 80, 21) + .06 * noise((N, N), 22, 22))[..., None]; c = gaussian_filter(c, (.6, .6, 0), mode="wrap")
    save("fabric-woven-charcoal", c, gaussian_filter(h + fuzz * .1, .7, mode="wrap") * .00030, [S, S], "Heathered charcoal upholstery cloth", mean="#454140", roughness=.93, normal_strength=.75, sheen=.10, sheen_color="#b8b0a8", sheen_roughness=.5)


def fleece(N, seed, amp=.0006):
    """Short plush: tufts that lie in slightly different directions."""
    f = noise((N, N), (2.2, 1.5), seed) * .55 + noise((N, N), 5, seed + 1) * .5 + noise((N, N), 16, seed + 2) * .5 + noise((N, N), .9, seed + 3) * .25; return f, f * amp * .30


def windowpane():
    """White plush with a check: pairs of thin dark lines one way, single wide gray ones and thin ones the other."""
    N, S = 1536, .36; f, h = fleece(N, 31); y, x = np.mgrid[0:N, 0:N] / N * S; bx, by = noise((N, N), 3, 41) * .0006, noise((N, N), 3, 42) * .0006
    base = np.ones((N, N, 3)) * lin("#e9e2d6") * np.exp(.030 * f)[..., None]
    def line(c, at, w, soft=.0006): return 1 / (1 + np.exp((np.abs((c - at + S / 2) % S - S / 2) - w / 2) / soft))
    warp = [(.030, .0024), (.048, .0024), (.150, .0024), (.168, .0024), (.270, .0024), (.288, .0024)]; cover = np.ones((N, N)); dark = np.zeros((N, N))
    for a, w in warp: dark = dark + .78 * line(x + bx, a, w)
    for a, w, s in ((.055, .0085, .46), (.145, .0030, .70), (.235, .0085, .46), (.325, .0030, .70)): dark = dark + s * line(y + by, a, w)
    k = np.clip(dark, 0, .96)[..., None]; ink = lin("#3d3836") * np.exp(.10 * f)[..., None]; c = base * (1 - k) + ink * k
    save("fabric-windowpane-cream", c, h, [S, S], "White plush throw with a thin dark windowpane check", roughness=.95, normal_strength=.8, sheen=.35, sheen_color="#fffaf0", sheen_roughness=.6)


def crochet():
    """Thick crochet in broad stripes. v runs across the stripes: cream, charcoal, gray, white, each about 95 mm. Rows of leaning double stitches."""
    H, W, SV, SU = 2048, 1024, .40, .20; rows, cols = 40, 20; y, x = np.mgrid[0:H, 0:W].astype(float); y += noise((H, W), 10, 51) * 1.2; x += noise((H, W), 10, 52) * 1.2; rh, cw = H / rows, W / cols; r = np.floor(y / rh); fy = y / rh - r
    height = np.full((H, W), -1.0); tint = np.zeros((H, W)); rr = r.astype(int) % rows
    for dr in (-1, 0, 1):                                  # each stitch: two yarns leaning together into a V, a loop on top
        R = r + dr; ly = fy - dr; off = (R % 2) * .5
        for dc in (-1, 0, 1):
            C = np.floor(x / cw - off) + dc; lx = x / cw - off - C - .5; rnd = np.sin((C % cols) * 12.9 + (R % rows) * 78.2) * .5
            for s in (-1, 1):
                ax = lx - s * (.10 + .22 * (1 - ly)) + rnd * .03; ay = ly - .5; d = (ax / .255) ** 2 + (np.maximum(0, np.abs(ay) - .30) / .28) ** 2; z = np.sqrt(np.clip(1 - d, 0, 1)) * (1 - .15 * np.abs(ay)) - (d > 1) * 1.5; twist = .07 * np.sin((lx * s * 6 + ly * 9) * 2.2)
                height = np.maximum(height, z + twist * (d < 1))
            d = (lx / .50) ** 2 + ((ly - .04) / .22) ** 2; z = .92 * np.sqrt(np.clip(1 - d, 0, 1)) - (d > 1) * 1.5 + .07 * np.sin((lx * 7 + ly * 6) * 2.4) * (d < 1); height = np.maximum(height, z)
    height = np.maximum(height, -.12); stripes = ["#e2d8c4"] * 9 + ["#4b4c50"] * 5 + ["#8f8a86"] * 6 + ["#b5afa8"] * 6 + ["#e6dfd2"] * 9 + ["#4b4c50"] * 5; col = np.array([lin(h) for h in stripes])
    f = noise((H, W), (1, 1.8), 61); wig = np.clip(np.floor(y / rh + .12 * np.sin(x / cw * 2 * math.pi)), 0, None).astype(int) % rows
    c = col[wig] * (.34 + .66 * np.clip(height + .15, 0, 1))[..., None] * np.exp(.09 * f + .06 * noise((H, W), 30, 62))[..., None]
    save("knit-crochet-stripe", c, gaussian_filter(height + f * .05, 1.6, mode="wrap") * .0022, [SU, SV], "Thick crochet in cream, charcoal, and gray stripes across v", roughness=.95, normal_strength=.8, sheen=.15, sheen_color="#e8e0d4", sheen_roughness=.6)


def floral():
    """Cream cotton with a loose vine of three-lobed flowers and leaves, block printed in black and warm gray. One picture, 0.54 m, not repeating."""
    N, S, Q = 2048, .54, 2; M = N * Q; img = Image.new("RGB", (M, M), "#e6dcc6"); d = ImageDraw.Draw(img); K, G, L = "#2f2b2a", "#8c8a87", "#b9b5ad"; r = np.random.default_rng(4); px = M / S
    P = lambda a: [(p[0] * px, (S - p[1]) * px) for p in a]; rot = lambda pts, a, at: [(at[0] + x * math.cos(a) - y * math.sin(a), at[1] + x * math.sin(a) + y * math.cos(a)) for x, y in pts]
    def curve(p, n=26):
        out = []
        for i in range(len(p) - 1):
            a, b, c, e = (np.array(p[min(max(k, 0), len(p) - 1)], float) for k in (i - 1, i, i + 1, i + 2)); out += [tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - e) * t * t + (3 * b - a - 3 * c + e) * t ** 3)) for t in np.arange(n) / n]
        return out + [tuple(p[-1])]
    def vine(p, w=.0062):
        c = curve(p); d.line(P(c), fill=K, width=int(w * px), joint="curve"); d.line(P(c), fill=G, width=int(w * .55 * px), joint="curve")
        for a, b in zip(c[::3], c[1::3]):
            t = np.subtract(b, a); t = t / (np.linalg.norm(t) + 1e-9); n = np.array([-t[1], t[0]]) * w * .42; d.line(P([np.add(a, n), np.subtract(np.add(a, t * .003), n)]), fill=K, width=int(.0013 * px))
    def ring(fn, n=120): return [fn(2 * math.pi * i / n) for i in range(n)]
    def leaf(at, a, l=.055, w=.017):
        side = lambda s, k: [(l * t, s * k * w * math.sin(math.pi * t ** .8) * (1 + .1 * s)) for t in np.linspace(0, 1, 24)]
        d.polygon(P(rot(side(1, 1) + side(-1, 1)[::-1], a, at)), fill=K); d.polygon(P(rot([(x + .001, y) for x, y in side(1, .78)] + [(x, 0.0008) for x, _ in side(1, 1)][::-1], a, at)), fill=L); d.polygon(P(rot([(x + .001, y) for x, y in side(-1, .78)] + [(x, -.0008) for x, _ in side(1, 1)][::-1], a, at)), fill=G)
        for t in np.linspace(.15, .85, 9):
            for s in (-1, 1): y = s * .7 * w * math.sin(math.pi * t ** .8); d.line(P(rot([(l * (t - .06), 0), (l * (t + .05), y)], a, at)), fill=K, width=int(.0011 * px))
    def clover(at, a, R=.034):                              # three round lobes, hatched inside, a light rim
        for k in range(3):
            q = a + (k - 1) * 2.0; c = (at[0] + math.cos(q) * R * .72, at[1] + math.sin(q) * R * .72)
            for f, col in ((.74, K), (.66, L), (.57, K), (.50, G)): d.polygon(P(ring(lambda t: (c[0] + R * f * math.cos(t) * (1 + .03 * math.sin(9 * t)), c[1] + R * f * math.sin(t)))), fill=col)
            for e in np.linspace(0, 2 * math.pi, 17)[:-1]: d.line(P([(c[0] + R * .16 * math.cos(e), c[1] + R * .16 * math.sin(e)), (c[0] + R * .46 * math.cos(e), c[1] + R * .46 * math.sin(e))]), fill=K, width=int(.0019 * px))
            d.polygon(P(ring(lambda t: (c[0] + R * .17 * math.cos(t), c[1] + R * .17 * math.sin(t)))), fill="#e6dcc6")
        d.polygon(P(ring(lambda t: (at[0] + R * .26 * math.cos(t), at[1] + R * .26 * math.sin(t)))), fill=K); d.polygon(P(ring(lambda t: (at[0] + R * .15 * math.cos(t), at[1] + R * .15 * math.sin(t)))), fill=L)
    def bloom(at, a, R=.058):                               # a fan flower: scalloped gray lace around a dark heart
        for f, n, col in ((1, 11, G), (.93, 11, L), (.80, 11, G), (.72, 9, K), (.63, 9, "#e6dcc6"), (.52, 7, K)):
            pts = [(0, -R * .18)] + [(R * f * math.cos(t) * (.90 + .10 * abs(math.sin(n * t / 2 + .3))), R * f * math.sin(t) * (.90 + .10 * abs(math.sin(n * t / 2 + .3)))) for t in np.linspace(-.35, math.pi + .35, 90)]; d.polygon(P(rot(pts, a, at)), fill=col)
        for t in np.linspace(-.2, math.pi + .2, 24): d.line(P(rot([(R * .82 * math.cos(t), R * .82 * math.sin(t)), (R * .90 * math.cos(t), R * .90 * math.sin(t))], a, at)), fill=K, width=int(.0013 * px))
        for t in np.linspace(.25, math.pi - .25, 6): d.polygon(P(rot([(0, 0)] + [(R * f * math.cos(t + s), R * f * math.sin(t + s)) for f, s in ((.24, -.16), (.40, -.10), (.46, 0), (.40, .10), (.24, .16))], a, at)), fill=L)
        d.polygon(P(ring(lambda t: (at[0] + R * .15 * math.cos(t), at[1] + R * .15 * math.sin(t)))), fill=G)
    vine([(-.02, .06), (.07, .11), (.17, .125), (.27, .10), (.38, .115), (.47, .17), (.56, .21)]); vine([(.17, .125), (.205, .185), (.215, .235)]); vine([(.38, .115), (.40, .19), (.385, .27), (.40, .325)]); vine([(-.02, .30), (.06, .345), (.13, .41), (.215, .44), (.27, .42)]); vine([(.13, .41), (.10, .47), (.12, .56)]); vine([(.27, .10), (.30, .06), (.30, -.02)]); vine([(.40, .50), (.45, .44), (.56, .41)])
    clover((.217, .262), 1.55, .036); clover((.292, .408), -.25, .035); clover((.480, .055), .6, .032); clover((.445, .455), 1.9, .030); bloom((.402, .335), 1.55 - math.pi / 2, .062); bloom((.055, .225), 2.5 - math.pi / 2, .056); bloom((.118, .515), 1.35 - math.pi / 2, .046); bloom((.53, .24), .9 - math.pi / 2, .044)
    for x, y, a, l in ((.085, .112, 2.2, .062), (.15, .13, -.95, .055), (.245, .112, .75, .050), (.33, .108, -.75, .058), (.40, .19, .45, .052), (.39, .235, 2.65, .050), (.45, .155, -.6, .052), (.07, .35, -.75, .052), (.115, .395, 2.4, .056), (.19, .437, 1.15, .052), (.30, .06, .35, .046), (.105, .46, -.1, .042), (.47, .43, -.9, .048), (.505, .425, .85, .044), (.03, .07, .95, .046), (.32, .50, 1.0, .055), (.255, .335, .2, .040), (.02, .455, 1.8, .050)): leaf((x, y), a, l, l * .30)
    a = np.asarray(img.resize((N, N), Image.LANCZOS), float) / 255; a = np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)
    y, x = np.mgrid[0:N, 0:N].astype(float); T = N / S * .00085; T = N / round(N / T); u, v = (x + noise((N, N), 9, 71) * .8) / T, (y + noise((N, N), 9, 72) * .8) / T; h = np.where((np.floor(u) + np.floor(v)) % 2 > 0, np.sin(math.pi * (u % 1)), np.sin(math.pi * (v % 1)))
    a = a * (.90 + .10 * h)[..., None] * np.exp(.035 * noise((N, N), (1.2, 14), 73) + .035 * noise((N, N), (14, 1.2), 74))[..., None]
    save("fabric-floral-clover", a, gaussian_filter(h, .8, mode="wrap") * .00014, [S, S], "Cream cotton with a block print of three-lobed flowers in black and gray. One picture for one pillow", roughness=.9, normal_strength=.6)


for f, mid in ((charcoal, "fabric-woven-charcoal"), (windowpane, "fabric-windowpane-cream"), (crochet, "knit-crochet-stripe"), (floral, "fabric-floral-clover")):
    if not WANT or mid in WANT: f()
