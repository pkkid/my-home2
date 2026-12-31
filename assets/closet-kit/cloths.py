#!/usr/bin/env python3
"""Makes the cloth, knit, and weave materials used in the closets:  uv run --with numpy --with pillow assets/closet-kit/cloths.py [id ...]
Every one repeats without a seam. Nothing here is a photo, all of it is original work."""
import json, math, pathlib, sys, zlib
import numpy as np
from PIL import Image
ROOT = pathlib.Path(__file__).resolve().parents[2]
hexa = lambda s: np.array([int(s[i:i + 2], 16) for i in (1, 3, 5)], float) / 255


def soft(n, size, seed):
    """Seamless clouds from -1 to 1. size: how many of them fit across."""
    r = np.random.default_rng(seed); f = np.fft.fft2(r.normal(size=(n, n))); k = np.hypot(*np.meshgrid(np.fft.fftfreq(n) * n, np.fft.fftfreq(n) * n)); a = np.real(np.fft.ifft2(f * np.exp(-(k / size) ** 2))); return a / np.abs(a).max()


def yarn(n, count, seed, amount):
    """One random value for each thread, count threads across n pixels."""
    r = np.random.default_rng(seed).normal(size=count) * amount; return r


def weave(n, warp, weft, kind, seed):
    """Height of a cloth, and which thread is on top (1: upright threads)."""
    y, x = np.mgrid[0:n, 0:n] / n; u, v = x * warp, y * weft; i, j = np.floor(u).astype(int), np.floor(v).astype(int); a, b = u - i - 0.5, v - j - 0.5
    if kind == "plain": up = (i + j) % 2 == 0; run = 1
    elif kind == "basket": up = (i // 2 + j) % 2 == 0; run = 1
    elif kind == "twill": up = (i + j) % 3 != 0; run = 1.6
    elif kind == "twill-left": up = (j - i) % 4 < 3; run = 1.8
    warpz = np.sqrt(np.clip(1 - (2.0 * a) ** 2, 0, 1)) * (0.75 + 0.25 * np.cos(np.pi * b / run)); weftz = np.sqrt(np.clip(1 - (2.0 * b) ** 2, 0, 1)) * (0.75 + 0.25 * np.cos(np.pi * a / run))
    return np.where(up, warpz, weftz * 0.92), up, i % warp, j % weft


def knit(n, wales, rows, ribs=0):
    """Stockinette: columns of little Vs."""
    y, x = np.mgrid[0:n, 0:n] / n; u = x * wales; i = np.floor(u); a = (u - i) * 2; left = a < 1; c = np.where(left, a, 2 - a); v = y * rows + c * 0.62; j = np.floor(v); b = v - j                      # each leg leans to the middle
    across = np.abs((c - 0.5) * 2); z = np.sqrt(np.clip(1 - (across * 0.96) ** 2, 0, 1)) * (0.45 + 0.55 * np.sin(np.pi * np.clip(b, 0, 1)) ** 0.7)
    if ribs: w = 0.5 + 0.5 * np.cos(2 * np.pi * x * ribs); z = z * (0.45 + 0.55 * w) + 1.6 * w
    return z, i.astype(int) % wales, j.astype(int) % rows


def normal(h, depth):
    """OpenGL normals from a height in pixels."""
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2 * depth; dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2 * depth; m = np.stack([-dx, dy, np.ones_like(h)], -1); m /= np.linalg.norm(m, axis=-1, keepdims=True); return m * 0.5 + 0.5


def save(mid, about, color, h, depth, size, rough=0.9, **more):
    d = ROOT / "materials" / mid; d.mkdir(exist_ok=True); f = d / "material.json"
    if f.exists() and "closet-kit" not in f.read_text(): raise SystemExit(f"{mid} belongs to somebody else")
    n = color.shape[0]; Image.fromarray((np.clip(color, 0, 1) * 255 + 0.5).astype(np.uint8)).save(d / "color.jpg", quality=92, subsampling=0); Image.fromarray((normal(h, depth) * 255 + 0.5).astype(np.uint8)).save(d / "normal.jpg", quality=93, subsampling=0)
    f.write_text(json.dumps({"id": mid, "about": about, "source": "made for this project (assets/closet-kit/cloths.py)", "license": "Original work", "color": "#ffffff", "size_m": [size, size], "texels_per_m": round(n / size), "roughness": rough, "normal_strength": 0.6, **more, "files": {"color": "color.jpg", "normal": "normal.jpg"}}, indent=2) + "\n"); print(mid)


def woven(mid, about, warp_c, weft_c, size=0.12, threads=96, kind="plain", n=512, depth=1.4, dark=0.30, slub=0.05, across=None, cloud=0.03, rough=0.9, **more):
    """warp_c, weft_c: a color, or a function from thread number (0 to 1) to a color."""
    s = zlib.crc32(mid.encode()) % 9999; h, up, i, j = weave(n, threads, threads, kind, s); pick = lambda c, t: np.array([hexa(c(k / threads)) if callable(c) else hexa(c) for k in range(threads)])[t]
    c = np.where(up[..., None], pick(warp_c, i), pick(weft_c, j)); tone = np.where(up, yarn(n, threads, s, slub)[i], yarn(n, threads, s + 1, slub if across is None else across)[j]); c = c * (1 + tone[..., None]) * (1 - dark + dark * h[..., None]) * (1 + cloud * soft(n, 5, s + 2)[..., None]); save(mid, about, c, h * 2, depth, size, rough, **more)


def knitted(mid, about, color, size=0.12, wales=40, rows=52, n=512, depth=1.8, dark=0.42, heather=0.0, second=None, ribs=0, rough=0.95, **more):
    s = zlib.crc32(mid.encode()) % 9999; h, i, j = knit(n, wales, rows, ribs); r = np.random.default_rng(s); c = np.ones((n, n, 1)) * hexa(color); hh = h / h.max()
    if callable(second): c = np.array([hexa(second(k / rows) or color) for k in range(rows)])[j]
    elif second: t = np.clip(0.5 + 1.4 * soft(n, 60, s) + r.normal(size=(n, n)) * 0.18, 0, 1)[..., None] * heather; c = c * (1 - t) + hexa(second) * t
    c = c * (1 + r.normal(size=(wales, rows))[i, j][..., None] * 0.025) * (1 - dark + dark * hh[..., None]) * (1 + 0.03 * soft(n, 5, s + 2)[..., None]); save(mid, about, c, h * 2, depth, size, rough, **more)


def wool(mid, about, a, b, size=0.16, n=512, **more):
    """Fulled wool coating: fibers in every direction, no thread to be seen."""
    s = zlib.crc32(mid.encode()) % 9999; r = np.random.default_rng(s); f = np.zeros((n, n))
    for k in range(10):                                    # short fibers: noise smeared along one direction after another
        t = np.pi * k / 10; g = np.fft.fft2(r.normal(size=(n, n))); X, Y = np.meshgrid(np.fft.fftfreq(n) * n, np.fft.fftfreq(n) * n); p, q = X * np.cos(t) + Y * np.sin(t), -X * np.sin(t) + Y * np.cos(t); z = np.real(np.fft.ifft2(g * np.exp(-(p / 28) ** 2 - (q / 170) ** 2))); f = np.maximum(f, z / z.std() + r.uniform(-0.2, 0.2))
    f = (f - f.min()) / (f.max() - f.min()); tw = weave(n, 64, 64, "twill", s)[0]; h = f * 1.5 + tw * 0.35; t = np.clip(0.5 + 1.6 * soft(n, 90, s + 3) + (f - 0.5) * 0.9, 0, 1)[..., None]; c = (hexa(a) * (1 - t) + hexa(b) * t) * (0.80 + 0.26 * f[..., None]) * (1 + 0.04 * soft(n, 5, s + 4)[..., None]); save(mid, about, c, h * 2, 1.0, size, 0.96, **more)


def flannel(t, lines):
    for a, b, c in lines:
        if a <= t < b: return c


def leather(mid, about, color, n=512, size=0.12, rough=0.5, **more):
    """Grain from cells around random points."""
    s = zlib.crc32(mid.encode()) % 9999; r = np.random.default_rng(s); q = r.uniform(0, n, (2600, 2)); y, x = np.mgrid[0:n, 0:n]; near = np.full((n, n), 1e9); second = near.copy(); g = {}
    for k, (a, b) in enumerate(q): g.setdefault((int(a // 16), int(b // 16)), []).append((a, b))
    G = n // 16
    for i in range(G):
        for j in range(G):
            yy, xx = y[i * 16:i * 16 + 16, j * 16:j * 16 + 16], x[i * 16:i * 16 + 16, j * 16:j * 16 + 16]; N = np.full((16, 16), 1e9); M = N.copy()
            for di in (-1, 0, 1):
                for dj in (-1, 0, 1):
                    for a, b in g.get(((i + di) % G, (j + dj) % G), []):
                        aa = a + (n if i + di >= G else -n if i + di < 0 else 0); bb = b + (n if j + dj >= G else -n if j + dj < 0 else 0); d = np.hypot(yy - aa, xx - bb); M = np.where(d < N, N, np.minimum(M, d)); N = np.minimum(N, d)
            near[i * 16:i * 16 + 16, j * 16:j * 16 + 16] = N; second[i * 16:i * 16 + 16, j * 16:j * 16 + 16] = M
    h = np.clip((second - near) / 4.5, 0, 1) ** 0.6; c = hexa(color) * (0.86 + 0.14 * h[..., None]) * (1 + 0.05 * soft(n, 4, s)[..., None]); save(mid, about, c, h * 2, 0.8, size, rough, **more)


def braid(mid, about, a, b, size=0.06, n=512, strands=6, **more):
    """Flat straw braid sewn side by side: a herringbone of flat stalks in every strip."""
    s = zlib.crc32(mid.encode()) % 9999; y, x = np.mgrid[0:n, 0:n] / n; v = y * strands; j = np.floor(v); f = v - j; half = f < 0.5; c = np.where(half, f, 1 - f) * 2; w = 14; u = x * w + np.where(half, 1, -1) * c * 0.9 + (j % 2) * 0.5 + 100; i = np.floor(u); t = u - i
    h = np.sqrt(np.clip(1 - (2 * t - 1) ** 2 * 0.9, 0, 1)) * (0.6 + 0.4 * np.sin(np.pi * np.clip(f, 0, 1)) ** 0.5) ; r = np.random.default_rng(s).uniform(size=(strands, w, 2)); tone = r[j.astype(int) % strands, i.astype(int) % w, half.astype(int)][..., None]; g = np.sin(c * 40 + tone[..., 0] * 9) * 0.02
    c = (hexa(a) * (1 - tone) + hexa(b) * tone) * (0.55 + 0.45 * h[..., None]) * (1 + g[..., None]); save(mid, about, c, h * 5, 1.1, size, 0.62, **more)


def grass(mid, about, a, b, n=512, size=0.10, **more):
    """Bundles of dried stalks along u, for basket weavers."""
    s = zlib.crc32(mid.encode()) % 9999; r = np.random.default_rng(s); k = 34; y = np.arange(n) / n * k; w = r.uniform(size=k); X = np.arange(n) / n; h = np.zeros((n, n)); t = np.zeros((n, n))
    for x in range(n): v = (y + 0.7 * np.sin(2 * np.pi * X[x]) + 0.3 * np.sin(6 * np.pi * X[x] + 1)) % k; i = v.astype(int) % k; f = v - np.floor(v); h[:, x] = np.sqrt(np.clip(1 - (2 * f - 1) ** 2, 0, 1)); t[:, x] = w[i]
    t = np.clip(t + 0.25 * soft(n, 20, s), 0, 1)[..., None]; c = (hexa(a) * (1 - t) + hexa(b) * t) * (0.5 + 0.5 * h[..., None]); save(mid, about, c, h * 3, 1.0, size, 0.75, **more)


SHEEN = lambda c, a=0.15: dict(sheen=a, sheen_color=c, sheen_roughness=0.5)
stripe = lambda t: "#5f83b4" if (t * 12) % 1 < 0.42 else "#eef0f0"
plaidw = lambda t: flannel(t, [(0, .30, "#7c2323"), (.30, .36, "#1d2430"), (.36, .40, "#cdbf9f"), (.40, .46, "#1d2430"), (.46, .70, "#7c2323"), (.70, .96, "#22303f"), (.96, 1.01, "#cdbf9f")])
breton = lambda t: "#26324a" if (t * 5) % 1 < 0.40 else None
ALL = {
    "cloth-wool-charcoal": lambda m: wool(m, "Fulled wool coating, dark gray", "#2b2c30", "#4a4b50", **SHEEN("#8d8f96", 0.22)),
    "cloth-nylon-olive": lambda m: woven(m, "Coated ripstop of a rain coat, olive", "#565b3c", "#4d5236", size=0.10, threads=128, depth=0.7, dark=0.14, slub=0.02, cloud=0.02, rough=0.52, **SHEEN("#a4a98a", 0.08)),
    "cloth-denim-blue": lambda m: woven(m, "Washed blue denim", lambda t: "#41597c", "#a9b4c0", kind="twill-left", size=0.10, threads=112, depth=1.5, slub=0.07, across=0.0, cloud=0.06, **SHEEN("#a5b2c4", 0.08)),
    "cloth-oxford-blue": lambda m: woven(m, "Light blue oxford shirting", "#8fb0d6", "#e9edf0", kind="basket", size=0.09, threads=96, slub=0.012, cloud=0.015, **SHEEN("#ffffff", 0.05), translucency=0.05),
    "cloth-stripe-blue": lambda m: woven(m, "White shirting with fine blue stripes", stripe, "#eef0f0", size=0.10, threads=120, slub=0.02, dark=0.22, translucency=0.05),
    "cloth-flannel-check": lambda m: woven(m, "Brushed flannel, red and navy check", plaidw, plaidw, kind="twill", size=0.13, threads=100, dark=0.22, **SHEEN("#c09a94", 0.18)),
    "cloth-crepe-rose": lambda m: woven(m, "Soft crepe of a blouse, dusty rose", "#c99a98", "#d3a7a4", size=0.10, threads=128, depth=0.9, dark=0.16, slub=0.015, cloud=0.015, rough=0.74, translucency=0.10, **SHEEN("#f0d6d2", 0.15)),
    "cloth-twill-khaki": lambda m: woven(m, "Cotton twill of trousers, khaki", "#a08c6b", "#ac9878", kind="twill", size=0.10, threads=104, depth=1.2, dark=0.22, slub=0.02, cloud=0.02),
    "cloth-canvas-natural": lambda m: woven(m, "Heavy unbleached cotton canvas", "#d6cab2", "#ddd2bb", size=0.12, threads=72, depth=1.9, dark=0.26, slub=0.03, cloud=0.02),
    "cloth-nylon-blue": lambda m: woven(m, "Tough packcloth of a sports bag, blue", "#27508c", "#2a5593", kind="basket", size=0.08, threads=96, depth=1.3, dark=0.28, slub=0.02, rough=0.62),
    "knit-wool-teal": lambda m: knitted(m, "Fine wool knit, teal", "#2d6a6e", wales=30, rows=40, **SHEEN("#8dbcbc", 0.25)),
    "knit-wool-mustard": lambda m: knitted(m, "Fine wool knit, mustard", "#c4912f", wales=30, rows=40, **SHEEN("#ecd08c", 0.25)),
    "knit-wool-navy": lambda m: knitted(m, "Fine wool knit, navy", "#27324b", wales=30, rows=40, second="#3d4a68", heather=0.35, **SHEEN("#76839e", 0.25)),
    "jersey-white": lambda m: knitted(m, "T-shirt jersey, off white", "#ecebe6", size=0.10, wales=72, rows=92, depth=1.0, dark=0.16, **SHEEN("#ffffff", 0.1)),
    "jersey-red": lambda m: knitted(m, "T-shirt jersey, tomato red", "#b23a30", size=0.10, wales=72, rows=92, depth=1.0, dark=0.24, **SHEEN("#e8a39b", 0.1)),
    "jersey-green": lambda m: knitted(m, "T-shirt jersey, soft green", "#6f9a77", size=0.10, wales=72, rows=92, depth=1.0, dark=0.24, **SHEEN("#c2dcc6", 0.1)),
    "jersey-breton": lambda m: knitted(m, "T-shirt jersey, off white with navy stripes", "#ecebe6", size=0.12, wales=80, rows=100, depth=1.0, dark=0.18, second=breton, **SHEEN("#ffffff", 0.1)),
    "fleece-blue": lambda m: knitted(m, "Sweatshirt cloth, royal blue heather", "#2f5490", size=0.10, wales=60, rows=76, depth=1.1, dark=0.26, second="#5577ab", heather=0.4, **SHEEN("#9db6da", 0.2)),
    "fleece-heather": lambda m: knitted(m, "Sweatshirt cloth, gray heather", "#8d8f93", size=0.10, wales=60, rows=76, depth=1.1, dark=0.24, second="#c3c4c6", heather=0.75, **SHEEN("#e4e4e6", 0.2)),
    "cloth-floral-summer": lambda m: floral(m, "Light cotton with small scattered flowers", "#f2f0e8", translucency=0.10),
    "cloth-umbrella-black": lambda m: woven(m, "Black umbrella cloth", "#15161a", "#17181c", size=0.08, threads=128, depth=0.5, dark=0.14, slub=0.02, cloud=0.02, rough=0.62, **SHEEN("#6a6c74", 0.08)),
    "leather-brown-shoe": lambda m: leather(m, "Smooth brown shoe leather", "#5a3520", rough=0.42),
    "leather-white-shoe": lambda m: leather(m, "Off white shoe leather", "#dcd8cf", rough=0.5, normal_strength=0.4),
    "straw-braid": lambda m: braid(m, "Braided straw of a sun hat", "#c9a566", "#e0c48c"),
    "seagrass-weaver": lambda m: grass(m, "Bundle of dried sea grass", "#8a6c43", "#c3a673"),
    "towel-terry-slate": lambda m: terry(m, "Terry towel, slate blue", "#5f7689"),
}


def floral(mid, about, ground, n=1024, size=0.24, threads=150, **more):
    """Small scattered flowers, painted with soft edges, on a plain weave."""
    from PIL import ImageDraw
    s = zlib.crc32(mid.encode()) % 9999; r = np.random.default_rng(s); k = 2; N = n * k; im = Image.new("RGB", (N, N), ground); d = ImageDraw.Draw(im); spots = []
    def every(f):                                          # drawn again across the edges, so that it repeats
        for a in (-N, 0, N):
            for b in (-N, 0, N): f(a, b)
    def petal(x, y, t, l, w, c):
        q = [(x + math.cos(t) * l * u + math.cos(t + math.pi / 2) * w * v, y + math.sin(t) * l * u + math.sin(t + math.pi / 2) * w * v) for u, v in [((1 - math.cos(p)) / 2, math.sin(p) * (0.55 + 0.45 * (1 - math.cos(p)) / 2)) for p in np.linspace(0, 2 * math.pi, 26)]]; every(lambda a, b: d.polygon([(i + a, j + b) for i, j in q], fill=c))
    tries = 0
    while len(spots) < 58 and tries < 9000:
        tries += 1; x, y = r.uniform(0, N, 2); big = len(spots) < 20; R = (0.062 if big else 0.030) * N * r.uniform(0.85, 1.12)
        if any(math.hypot((x - a + N / 2) % N - N / 2, (y - b + N / 2) % N - N / 2) < (R + q) * 1.02 for a, b, q in spots): continue
        spots.append((x, y, R)); t0 = r.uniform(0, 6.28)
        if big:
            for g in range(2): t = t0 + 2.4 + g * 0.7; petal(x + math.cos(t) * R * 0.55, y + math.sin(t) * R * 0.55, t, R * 0.62, R * 0.15, ["#5d7f63", "#7b9a76"][g])
            c = ["#4a74ad", "#7ba0cf", "#e2b04a", "#d98272"][int(r.integers(0, 4))]; m = int(r.integers(5, 8))
            for g in range(m): petal(x, y, t0 + g * 2 * math.pi / m, R * 0.66, R * 0.24, c)
            every(lambda a, b: d.ellipse((x + a - R * 0.17, y + b - R * 0.17, x + a + R * 0.17, y + b + R * 0.17), fill="#f3e2a4" if c != "#e2b04a" else "#7a4e2c"))
        elif len(spots) % 2:
            for g in range(5): petal(x, y, t0 + g * 1.2566, R * 0.72, R * 0.27, "#93b4db")
            every(lambda a, b: d.ellipse((x + a - R * 0.2, y + b - R * 0.2, x + a + R * 0.2, y + b + R * 0.2), fill="#e2b04a"))
        else:
            for g in (-1, 0, 1): petal(x, y, t0 + g * 0.65, R * (1.0 if g == 0 else 0.75), R * 0.17, "#7b9a76")
    p = np.asarray(im.resize((n, n), Image.LANCZOS), float) / 255; h, up, i, j = weave(n, threads, threads, "plain", s); c = p * (0.90 + 0.10 * h[..., None]) * (1 + 0.02 * soft(n, 5, s)[..., None]); save(mid, about, c, h * 1.4, 0.8, size, 0.82, **more)


def terry(mid, about, color, n=512, size=0.10):
    s = zlib.crc32(mid.encode()) % 9999; r = np.random.default_rng(s); f = soft(n, 70, s) * 0.5 + soft(n, 34, s + 1) * 0.5; f = (f - f.min()) / (f.max() - f.min()); y, x = np.mgrid[0:n, 0:n] / n; loops = np.sin(2 * np.pi * (x * 40 + 0.6 * soft(n, 20, s + 5))) * np.sin(2 * np.pi * (y * 40 + 0.6 * soft(n, 20, s + 6))); h = np.clip(0.5 + 0.35 * loops + (f - 0.5) * 0.9, 0, 1); c = hexa(color) * (0.62 + 0.46 * h[..., None]) * (1 + 0.04 * soft(n, 5, s + 2)[..., None]); save(mid, about, c, h * 5, 1.2, size, 0.96, **SHEEN("#c6d2dc", 0.3))


if __name__ == "__main__":
    for m in sys.argv[1:] or ALL: ALL[m](m)
