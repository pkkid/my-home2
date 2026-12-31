"""Prints and cottons for the beds of the two kids' rooms, all our own designs.

    uv run -q --with pillow --with numpy --with scipy materials/print-web-red/make.py [material ...]

print-web-red: comforter, a big pale gray spider of our own on a web of slate lines, red fading to slate blue at the edges.
print-web-white: a red pillow with thin white webs. fabric-navy-pane: navy cotton with an off-white window-pane grid.
print-leaf-blocks: a green pillow of blocky leaves. fabric-cotton-marble: white cotton with thin gray veins. fabric-cotton-white, fabric-cotton-ice: plain sheets.
"""
import json, math, pathlib, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as nd
ROOT = pathlib.Path(__file__).resolve().parents[2]
hexa = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float)


def save(mid, about, picture, size, normal=None, **spec):
    out = ROOT / "materials" / mid; out.mkdir(exist_ok=True); files = {"color": "color.jpg"}; Image.fromarray(np.clip(picture + 0.5, 0, 255).astype(np.uint8)).save(out / "color.jpg", quality=92)
    if normal is not None: Image.fromarray((np.clip(normal, 0, 1) * 255 + 0.5).astype(np.uint8)).save(out / "normal.jpg", quality=92); files["normal"] = "normal.jpg"
    (out / "material.json").write_text(json.dumps({"id": mid, "about": about, "source": "made for this project (materials/print-web-red/make.py)", "license": "made for this project", "roughness": 0.86, "size_m": size, **spec, "files": files}, indent=2) + "\n"); print(mid)


def bumps(h, k):
    gx, gy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2 * k, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2 * k; n = np.stack([-gx, gy, np.ones_like(h)], -1); return n / np.linalg.norm(n, axis=2, keepdims=True) * 0.5 + 0.5


def cloud(r, sh, s): q = nd.gaussian_filter(r.normal(size=sh), s, mode="wrap"); return q / q.std()


def weave(r, n, threads):
    """A plain weave, threads per tile."""
    y, x = np.mgrid[0:n, 0:n] / n * threads * math.pi; slub = cloud(r, (n, n), (1, 30)), cloud(r, (n, n), (30, 1)); return np.where(np.sin(x) * np.sin(y) > 0, np.abs(np.sin(x)) * (1 + 0.15 * slub[1]), np.abs(np.sin(y)) * (1 + 0.15 * slub[0]))


def cotton(mid, about, color):
    r = np.random.default_rng(3); n = 1024; w = weave(r, n, 170); wr = sum(cloud(r, (n, n), s) * a for s, a in ((14, 0.9), (32, 1.8), (6, 0.25))); c = hexa(color) * (0.965 + 0.05 * w + 0.008 * cloud(r, (n, n), 20))[..., None]; save(mid, about, c, [0.32, 0.32], bumps(w * 0.55 + wr, 0.55), sheen=0.10)


def web():
    W, H = 4096, 3632; k = W / 2.2; cx, cy = W * 0.52, H * 0.47; r = np.random.default_rng(5); y, x = np.mgrid[0:H // 4, 0:W // 4] * 4.0; d = np.hypot((x - cx) / (W * 0.5), (y - cy) / (H * 0.5)); d = d * 0.84 + 0.018 * cloud(r, d.shape, 60)
    stops = [(0.0, "#a91f22"), (0.60, "#9d1f22"), (0.82, "#7e2530"), (0.98, "#5a3a4c"), (1.14, "#474d69"), (1.45, "#33394f")]; base = np.stack([np.interp(d, [s for s, _ in stops], [hexa(c)[i] for _, c in stops]) for i in range(3)], -1) * (1 + 0.035 * cloud(r, d.shape, 9)[..., None]); im = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)
    dots = Image.new("L", (W, H), 0); q = ImageDraw.Draw(dots); step = 34                    # small darker lozenges in the red field, like a knitted suit
    for j in range(0, H // step * 2):
        for i in range(W // step + 1):
            a, b = i * step + (j % 2) * step / 2, j * step / 2; e = math.hypot((a - cx) / (W * 0.5), (b - cy) / (H * 0.5)); s = 6.5 * max(0, 1 - e / 0.85)
            if s > 1: q.polygon([(a - s, b), (a, b - s * 0.7), (a + s, b), (a, b + s * 0.7)], fill=int(95 * min(1, s / 5)))
    im.paste(Image.new("RGB", (W, H), "#6d1119"), (0, 0), dots)
    lines = Image.new("L", (W, H), 0); q = ImageDraw.Draw(lines); spokes = [math.radians(a) for a in (-86, -57, -31, -8, 14, 38, 63, 92, 118, 143, 168, 191, 214, 240)]; R = [0.16, 0.33, 0.52, 0.74, 0.99, 1.27, 1.6]
    at = lambda a, t: (cx + math.cos(a) * t * W * 0.5, cy + math.sin(a) * t * W * 0.5)
    def stroke(points, w0, w1):
        for i, (a, b) in enumerate(zip(points, points[1:])): w = w0 + (w1 - w0) * i / len(points); q.line([a, b], fill=235, width=max(2, round(w))); q.ellipse([b[0] - w / 2, b[1] - w / 2, b[0] + w / 2, b[1] + w / 2], fill=235)
    for a in spokes: stroke([at(a + 0.012 * math.sin(t * 7 + a), t) for t in np.linspace(0.05, 1.7, 40)], 16, 52)
    for i, a in enumerate(spokes):
        b = spokes[(i + 1) % len(spokes)] + (2 * math.pi if i == len(spokes) - 1 else 0)
        for j, t in enumerate(R): t0, t1 = t * (1 + 0.05 * math.sin(i * 2.1 + j)), t * (1 + 0.05 * math.sin((i + 1) % len(spokes) * 2.1 + j)); stroke([at(a + (b - a) * u, (t0 + (t1 - t0) * u) * math.cos((b - a) / 2) / math.cos((b - a) * (u - 0.5))) for u in np.linspace(0, 1, 14)], 14 + 8 * j, 14 + 8 * j)
    tint = Image.fromarray(np.clip(np.stack([np.interp(d, [0, 0.55, 1.0, 1.5], [hexa(c)[i] for c in ("#4a1a26", "#4a3a56", "#4d5478", "#3c4668")]) for i in range(3)], -1), 0, 255).astype(np.uint8)).resize((W, H)); im.paste(tint, (0, 0), lines.filter(ImageFilter.GaussianBlur(2)))
    star = Image.new("RGBA", (W, H), (0, 0, 0, 0)); q = ImageDraw.Draw(star); U = W * 0.93; cy2 = cy - H * 0.06       # our own spider: a cut stone for a body, eight jointed legs, each half in light and half in shade
    pt = lambda s, x, y_: Vector2(cx + s * x * U, cy2 + y_ * U); LIGHT, DARK, MID = "#c3c4cd", "#83859a", "#a3a4b2"
    def limb(a, b, w0, w1, s):
        l = math.hypot(b.x - a.x, b.y - a.y); u = Vector2((b.x - a.x) / l, (b.y - a.y) / l); n = Vector2(-u.y, u.x)
        for side in (1, -1): up = side * s * (1 if u.x * s > 0 else -1) < 0; q.polygon([a.t, (a + u * l * 0.10 + n * w0 * side).t, (a + u * l * 0.80 + n * (w0 * 0.35 + w1 * 0.65) * side).t, b.t], fill=LIGHT if up else DARK)
    for s in (-1, 1):
        for path in (((0.020, -0.050), (0.095, -0.150), (0.075, -0.270), (0.135, -0.385)), ((0.030, -0.030), (0.165, -0.085), (0.265, -0.205), (0.390, -0.225)), ((0.030, -0.005), (0.170, 0.020), (0.290, 0.130), (0.400, 0.235)), ((0.022, 0.015), (0.115, 0.095), (0.150, 0.250), (0.235, 0.400))):
            P = [pt(s, *p) for p in path]
            for a, b, w0, w1 in ((P[2], P[3], 52, 6), (P[1], P[2], 64, 40), (P[0], P[1], 58, 46)): limb(a, b, w0, w1, s)
            for g, r_ in ((P[1], 40), (P[2], 34)): q.polygon([(g.x, g.y - r_), (g.x + r_, g.y), (g.x, g.y + r_), (g.x - r_, g.y)], fill=MID)
        q.polygon([pt(s, 0.004, -0.062).t, pt(s, 0.022, -0.074).t, pt(s, 0.020, -0.108).t, pt(s, 0.008, -0.090).t], fill=LIGHT if s < 0 else MID)      # the jaws
        for (x0, a), (x1, b), c in (((0.0, -0.078), (0.034, -0.052), (LIGHT, MID)), ((0.034, -0.052), (0.040, -0.010), (MID, DARK)), ((0.040, -0.010), (0.016, 0.030), (LIGHT, DARK))): q.polygon([pt(s, 0, -0.022).t, pt(s, x0, a).t, pt(s, x1, b).t], fill=c[s > 0])
        q.polygon([pt(s, 0, -0.022).t, pt(s, 0.016, 0.030).t, pt(s, 0, 0.034).t], fill=(MID, DARK)[s > 0]); core = (0, 0.115)
        ab = [(0.0, 0.026), (0.036, 0.046), (0.062, 0.092), (0.058, 0.150), (0.030, 0.210), (0.0, 0.245)]                                               # the abdomen, eight facets
        for (a, b), c in zip(zip(ab, ab[1:]), (("#d3d4da", "#a9aab7"), ("#b9bac5", "#8d8fa2"), ("#a6a7b6", "#777a90"), ("#b3b4c0", "#888a9e"), ("#c8c9d1", "#9b9cab"))): q.polygon([pt(s, *core).t, pt(s, *a).t, pt(s, *b).t], fill=c[s > 0])
        for y_ in (0.150, 0.178, 0.204): x = 0.050 - (y_ - 0.150) * 0.55; q.polygon([pt(s, 0, y_ + 0.010).t, pt(s, x, y_ - 0.006).t, pt(s, x * 0.98, y_ + 0.001).t, pt(s, 0, y_ + 0.018).t], fill="#5f5a73")
    mask = star.split()[3]; sh = Image.new("L", (W, H), 0); sh.paste(mask, (34, 40)); im.paste(Image.new("RGB", (W, H), "#3c1a26"), (0, 0), sh.filter(ImageFilter.GaussianBlur(3)).point(lambda v: int(v * 0.8))); rim = mask.filter(ImageFilter.MaxFilter(13)); im.paste(Image.new("RGB", (W, H), "#5b4152"), (0, 0), rim); im.paste(star, (0, 0), mask)
    im = np.asarray(im.resize((W // 2, H // 2), Image.LANCZOS), float); im = im * (1 + 0.02 * cloud(r, im.shape[:2], 1.2)[..., None]); save("print-web-red", "Cotton comforter cover, a big pale gray spider of our own on a web of slate lines, red fading to slate blue. One picture, uv from 0 to 1", im, [2.2, 1.95], color="#e6dede", sheen=0.12)


class Vector2:
    def __init__(s, x, y): s.x, s.y = x, y
    def __add__(s, o): return Vector2(s.x + o.x, s.y + o.y)
    def __sub__(s, o): return Vector2(s.x - o.x, s.y - o.y)
    def __mul__(s, k): return Vector2(s.x * k, s.y * k)
    @property
    def t(s): return (s.x, s.y)


def webs():
    n = 2048; r = np.random.default_rng(6); im = Image.new("RGB", (n, n), "#a3191f"); q = ImageDraw.Draw(im)
    for ox, oy, size, turn in ((420, 380, 330, 0.1), (1370, 250, 230, 0.5), (980, 930, 380, 0.3), (1760, 850, 270, 0.0), (300, 1240, 280, 0.7), (1500, 1530, 370, 0.2), (720, 1720, 290, 0.45), (1990, 1990, 210, 0.3)):
        k = 9; reach = [size * r.uniform(0.82, 1.12) for _ in range(k)]; A = [turn + 2 * math.pi * i / k + r.uniform(-0.10, 0.10) for i in range(k)]
        for dx in (-n, 0, n):
            for dy in (-n, 0, n):
                x, y = ox + dx, oy + dy
                if not (-450 < x < n + 450 and -450 < y < n + 450): continue
                for a, l in zip(A, reach): q.line([(x, y), (x + math.cos(a) * l, y + math.sin(a) * l)], fill="#e6ddd8", width=6)
                for t in (0.16, 0.32, 0.50, 0.70, 0.92):
                    for i in range(k):
                        a, b = A[i], A[(i + 1) % k] + (2 * math.pi if i == k - 1 else 0); l0, l1 = reach[i] * t, reach[(i + 1) % k] * t; q.line([(x + math.cos(a + (b - a) * u) * (l0 + (l1 - l0) * u) * (1 - 0.16 * math.sin(math.pi * u)), y + math.sin(a + (b - a) * u) * (l0 + (l1 - l0) * u) * (1 - 0.16 * math.sin(math.pi * u))) for u in np.linspace(0, 1, 9)], fill="#e6ddd8", width=5, joint="curve")
    a = np.asarray(im.resize((n // 2, n // 2), Image.LANCZOS), float); save("print-web-white", "Red cotton with thin white webs", a * (1 + 0.025 * cloud(r, a.shape[:2], 1.2)[..., None]), [0.60, 0.60], sheen=0.12)


def pane():
    n = 1024; r = np.random.default_rng(8); w = weave(r, n, 150); y, x = np.mgrid[0:n, 0:n] % (n // 3); g = np.minimum(np.minimum(x, n // 3 - x), np.minimum(y, n // 3 - y)); m = np.clip((17 - g + 0.3 * cloud(r, (n, n), 3)) / 3, 0, 1)[..., None]
    c = hexa("#1b2438") * (1 - m) + hexa("#d6d1c4") * m; save("fabric-navy-pane", "Navy cotton with an off-white window-pane grid", c * (0.95 + 0.07 * w)[..., None], [0.255, 0.255], bumps(w * 0.5 + 0.7 * m[..., 0] + 1.4 * cloud(r, (n, n), 22), 0.5), sheen=0.12)


def leaves():
    n, g = 1024, 64; r = np.random.default_rng(14); cols = [hexa(c) for c in ("#2f5a45", "#3e7354", "#56906a", "#7bab84", "#1f4438", "#486b66", "#9dbf9b", "#27503f")]; f = nd.gaussian_filter(r.normal(size=(g, g)), 2.2, mode="wrap") * 5; ix = np.digitize(f + r.normal(size=(g, g)) * 0.35, [-1.3, -0.7, -0.2, 0.25, 0.7, 1.2]); order = [4, 7, 0, 5, 1, 2, 3]; c = np.array([[cols[order[v]] for v in row] for row in ix])
    a = np.kron(c, np.ones((n // g, n // g, 1))); y, x = np.mgrid[0:n, 0:n] % (n // g); a = a * np.where((x < 1) | (y < 1), 0.86, 1.0)[..., None] * np.where((x > n // g - 3) & (y > n // g - 5), 1.08, 1.0)[..., None]; save("print-leaf-blocks", "Cotton printed with leaves made of small squares", a * (1 + 0.025 * cloud(r, (n, n), 1.2)[..., None]), [0.62, 0.62], sheen=0.12)


def marble():
    n = 1024; r = np.random.default_rng(4); v = np.zeros((n, n))
    y, x = np.mgrid[0:n, 0:n] / n
    for (fx, fy), wide, bend, dark in (((1, 2), 0.016, 0.22, 1.0), ((2, 1), 0.010, 0.30, 0.7), ((-1, 3), 0.008, 0.26, 0.55), ((3, 4), 0.010, 0.34, 0.35)):      # long wandering veins, broken where the stone is dense
        q = fx * x + fy * y + bend * cloud(r, (n, n), 90) + 0.10 * bend * cloud(r, (n, n), 22) + 0.03 * bend * cloud(r, (n, n), 6); e = np.abs((q + 0.5) % 1 - 0.5); t = np.clip(0.35 + 0.6 * cloud(r, (n, n), 60), 0, 1.2); v += dark * t * (np.exp(-e / (wide * (0.3 + t))) * 0.75 + 0.22 * np.exp(-e / (wide * 5)))
    v = np.clip(nd.gaussian_filter(v, 0.8), 0, 1); w = weave(r, n, 220); c = hexa("#e4e2de") * (1 - 0.62 * v)[..., None] * (0.97 + 0.04 * w[..., None]); save("fabric-cotton-marble", "White cotton with a print of thin gray stone veins", c, [0.6, 0.6], bumps(w * 0.4 + 1.6 * cloud(r, (n, n), 22), 0.5), sheen=0.10)


MAKE = {"print-web-red": web, "print-web-white": webs, "fabric-navy-pane": pane, "print-leaf-blocks": leaves, "fabric-cotton-marble": marble, "fabric-cotton-white": lambda: cotton("fabric-cotton-white", "White percale sheet and pillowcases, softly creased", "#dedbd4"), "fabric-cotton-ice": lambda: cotton("fabric-cotton-ice", "Pale blue percale sheet, softly creased", "#a9bfd6")}
for k in sys.argv[1:] or MAKE: MAKE[k]()
