"""Original drawings for the kids' rooms: a runner with a row of cats, a desk mat with waves, the tops of keycaps, a gecko wall sticker, and a boxed set of books.
Also the plush cloths of the stuffed animals. Makes print-cat-runner, print-waves-navy, print-keys-cream, decal-gecko, print-book-box, plush-white, plush-black, plush-yellow, plush-orange.
Run: pipeline/capped.sh 4 uv run -q --with pillow --with numpy --with scipy --with shapely materials/print-cat-runner/make.py"""
import json, math, pathlib, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy.ndimage import gaussian_filter
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
R = pathlib.Path(__file__).resolve().parents[1]; ME = "drawn by materials/print-cat-runner/make.py"; rng = np.random.default_rng(5)


def write(name, spec, extra=None, **pics):
    f = R / name; f.mkdir(exist_ok=True); files = {}
    for k, a in pics.items(): (a if isinstance(a, Image.Image) else Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))).save(f / f"{k}.jpg", quality=92); files[k] = f"{k}.jpg"
    (f / "material.json").write_text(json.dumps({"id": name, "license": "made for this project", "source": ME, **spec, "files": files}, indent=2) + "\n")
    if extra is not None: (f / "shape.json").write_text(json.dumps(extra) + "\n")


def bumps(h, s): gx, gy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * s, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * s; N = np.stack([-gx, gy, np.ones_like(h)], -1); return (N / np.linalg.norm(N, axis=-1, keepdims=True) * 0.5 + 0.5) * 255
def cloth(im, k=0.05, size=1.0): a = np.asarray(im, float); g = gaussian_filter(rng.standard_normal(a.shape[:2]), size); return a * (1 + k * g / g.std())[..., None]
def arc(c, r, a, b, n=20): return [(c[0] + r[0] * math.cos(math.radians(a + (b - a) * i / n)), c[1] + r[1] * math.sin(math.radians(a + (b - a) * i / n))) for i in range(n + 1)]


def cats():
    """1.15 x 0.40 m. Seven sleepy cats behind a hill, and paw prints on it."""
    K = 3560; W, H = int(1.15 * K / 2) * 2, int(0.40 * K / 2) * 2; im = Image.new("RGB", (W, H), "#7f909d"); d = ImageDraw.Draw(im); m = lambda x, y: (x * K, H - y * K); ink = "#4d4744"; r = random.Random(4)
    fur = [("#e7b592", "#c98458", 1), ("#5d5a5c", "#3f3d40", 0), ("#f0e6d8", "#d49a68", 2), ("#a9a8ab", "#7d7c82", 1), ("#f4efe6", "#f4efe6", 0), ("#b9b2ab", "#8b8078", 1), ("#ecc6ad", "#d79d7c", 0)]; x = 0.105
    for i, (c, dark, kind) in enumerate(fur):
        w = (0.120, 0.108, 0.128, 0.116, 0.130, 0.112, 0.118)[i]; h = (0.150, 0.175, 0.140, 0.182, 0.150, 0.172, 0.136)[i]; b = 0.105; cx = x + w / 2; top = b + h; x += w + 0.018
        body = [m(cx - w / 2, b - 0.03)] + [m(*p) for p in [(cx - w / 2, b), (cx - w / 2 * 0.98, b + h * 0.45), (cx - w / 2 * 0.90, top - 0.020)]] + [m(*p) for p in [(cx - w * 0.44, top + 0.020), (cx - w * 0.36, top + 0.0225), (cx - w * 0.20, top - 0.002)]] + [m(*p) for p in [(cx, top + 0.001), (cx + w * 0.20, top - 0.002), (cx + w * 0.36, top + 0.0225), (cx + w * 0.44, top + 0.020)]] + [m(*p) for p in [(cx + w / 2 * 0.90, top - 0.020), (cx + w / 2 * 0.98, b + h * 0.45), (cx + w / 2, b), (cx + w / 2, b - 0.03)]]
        shape = Polygon(body).buffer(0).buffer(-0.006 * K).buffer(0.012 * K).buffer(-0.006 * K); d.polygon(list(shape.exterior.coords), fill=c)
        if kind == 1:
            for s in (-1, 0, 1): q = Polygon([m(cx + s * 0.012 - 0.003, top + 0.01), m(cx + s * 0.012 + 0.003, top + 0.01), m(cx + s * 0.010 + 0.0015, top - 0.026 + abs(s) * 0.006), m(cx + s * 0.010 - 0.0015, top - 0.026 + abs(s) * 0.006)]).intersection(shape); d.polygon(list(q.exterior.coords), fill=dark) if not q.is_empty and q.geom_type == "Polygon" else None
        if kind == 2:
            for q in (Point(m(cx + w * 0.34, top - 0.01)).buffer(0.032 * K), Point(m(cx - w * 0.40, b + 0.04)).buffer(0.026 * K)): q = q.intersection(shape); d.polygon(list(q.exterior.coords), fill=dark)
        for s in (-1, 1): q = Polygon([m(cx + s * w * 0.415, top + 0.0125), m(cx + s * w * 0.355, top + 0.0145), m(cx + s * w * 0.29, top + 0.001), m(cx + s * w * 0.42, top - 0.005)]); d.polygon(list(q.exterior.coords), fill="#d99c92" if i != 1 else "#8d6f6d")
        d.line(list(shape.exterior.coords), fill=ink, width=int(0.0022 * K), joint="curve"); f = top - 0.042; white = "#d9d2ca" if i == 1 else ink
        for s in (-1, 1):
            e = (cx + s * 0.021, f); px = m(*e)
            if i in (0, 3, 5): d.line([(p[0], p[1]) for p in arc(px, (0.0070 * K, 0.0052 * K), 10, 170)], fill=white, width=int(0.0026 * K), joint="curve")
            elif i in (2, 6): d.line([(p[0], p[1]) for p in arc((px[0], px[1] + 0.003 * K), (0.0070 * K, 0.0055 * K), 190, 350)], fill=white, width=int(0.0026 * K), joint="curve")
            else: q = 0.0036 * K; d.ellipse([px[0] - q, px[1] - q * 1.25, px[0] + q, px[1] + q * 1.25], fill=white)
            q = m(cx + s * 0.035, f - 0.012); d.ellipse([q[0] - 0.0065 * K, q[1] - 0.0040 * K, q[0] + 0.0065 * K, q[1] + 0.0040 * K], fill="#e39d94" if i != 1 else "#7c5f5f")
            for t in (-1, 1): d.line([m(cx + s * 0.043, f - 0.006 + t * 0.003), m(cx + s * (0.056), f - 0.004 + t * 0.0065)], fill=white, width=int(0.0013 * K))
        n = m(cx, f - 0.008); d.polygon([(n[0] - 0.0030 * K, n[1] - 0.0014 * K), (n[0] + 0.0030 * K, n[1] - 0.0014 * K), (n[0], n[1] + 0.0022 * K)], fill="#c97f78")
        for s in (-1, 1): d.line(arc((n[0] + s * 0.0040 * K, n[1] + 0.002 * K), (0.0040 * K, 0.0040 * K), 10, 170), fill=white, width=int(0.0017 * K), joint="curve")
        for s in (-1, 1): q = m(cx + s * 0.018, b + 0.004); d.ellipse([q[0] - 0.014 * K, q[1] - 0.010 * K, q[0] + 0.014 * K, q[1] + 0.012 * K], fill=c, outline=ink, width=int(0.0018 * K))
    top = [(t, 0.108 + 0.004 * math.sin(t * 9 + 1)) for t in np.linspace(0, 1.15, 60)]; d.polygon([m(0, 0)] + [m(*p) for p in top] + [m(1.15, 0)], fill="#454c5c"); d.line([m(*p) for p in top], fill="#363c4a", width=int(0.002 * K))
    for i in range(9):
        px, py, a = 0.11 + i * 0.117, 0.052 + 0.016 * (-1) ** i, r.uniform(-0.5, 0.5) + 0.35; s = 0.85 + 0.25 * (i % 3) / 2
        def dot(u, v, ru, rv): q = [(px + s * ((u + ru * math.cos(t)) * math.cos(a) - (v + rv * math.sin(t)) * math.sin(a)), py + s * ((u + ru * math.cos(t)) * math.sin(a) + (v + rv * math.sin(t)) * math.cos(a))) for t in np.linspace(0, 6.283, 24)]; d.polygon([m(*p) for p in q], fill="#dfe3e6")
        dot(0, -0.003, 0.0095, 0.0078)
        for u, v in ((-0.0115, 0.0065), (-0.0042, 0.0115), (0.0042, 0.0115), (0.0115, 0.0065)): dot(u, v, 0.0030, 0.0040)
    for i in range(16): px, py = r.uniform(0.04, 1.11), r.uniform(0.335, 0.385); q = m(px, py); s = r.uniform(0.0016, 0.0030) * K; d.ellipse([q[0] - s, q[1] - s, q[0] + s, q[1] + s], fill="#b9c4cc")
    d.rectangle([0, 0, W - 1, H - 1], outline="#586370", width=int(0.0055 * K)); im = im.resize((W // 2, H // 2), Image.LANCZOS); h = rng.standard_normal((H // 2, W // 2)); write("print-cat-runner", {"about": "Runner with a row of cats and paw prints. One picture", "size_m": [1.15, 0.40], "roughness": 0.96, "normal_strength": 0.6, "sheen": 0.3}, color=cloth(im, 0.055, 0.9), normal=bumps(gaussian_filter(h, 1.1), 1.0))


def waves():
    """0.80 x 0.35 m. Rolling waves with curling tops, drawn as bands of ink strokes with torn foam."""
    K = 5120; W, H = int(0.8 * K), int(0.35 * K); im = Image.new("RGB", (W, H), "#161b2b"); d = ImageDraw.Draw(im); r = random.Random(9); m = lambda x, y: (x * K, H - y * K); foam, mid, deep = "#eceded", "#8c99ab", "#2b3853"
    def wave(x0, base, width, height, curl, seed):
        """One swell: the back rises from the left, the top curls over to the right."""
        q = random.Random(seed); P = []
        for i in range(90): t = i / 89; P.append((x0 + width * t * 0.72, base + height * (0.5 - 0.5 * math.cos(math.pi * t ** 1.15)) + 0.004 * math.sin(t * 9 + seed)))
        c = (P[-1][0] + curl * 0.10, P[-1][1] - curl); S = [(c[0] + curl * (1 - 0.72 * i / 60) * math.cos(math.radians(96 - 4.6 * i)), c[1] + curl * (1 - 0.72 * i / 60) * math.sin(math.radians(96 - 4.6 * i))) for i in range(61)]; crest = P + S
        front = [(S[14][0] - 0.010 - 0.012 * math.sin(math.pi * t), S[14][1] + (base - 0.06 - S[14][1]) * t) for t in np.linspace(0.05, 1, 24)]; front = [(p[0] + width * 0.34 * ((i / 23) ** 2.2), p[1]) for i, p in enumerate(front)]
        d.polygon([m(*p) for p in P + S[:15] + front + [(front[-1][0] + 0.02, -0.02), (x0, -0.02)]], fill=deep)
        for k in range(26):                                # strokes that follow the swell
            t0 = k / 26; line = []
            for i in range(60): t = i / 59; a = P[int(min(89, 20 + 69 * t))]; b = front[int(min(23, 23 * (0.15 + 0.85 * t0)))]; s = t ** 1.6; dy = (0.008 + 0.0125 * k) * (0.55 + 0.45 * t); line.append((a[0] * (1 - 0.30 * s * t0) + b[0] * 0.30 * s * t0, a[1] - dy))
            line = [p for p in line if p[1] > base - 0.058]
            if len(line) > 6: lo = int(len(line) * q.uniform(0, 0.25)); hi = int(len(line) * q.uniform(0.7, 1)); draw(line[lo:hi], q.uniform(0.0010, 0.0032) * (1.3 if k % 3 == 0 else 0.8), foam if k % 3 != 1 else mid)
        for w, col in ((0.0105, foam), (0.0050, "#cfd6dd")): draw(crest[24:], w, col, 0.35)
        for i in range(34, len(crest) - 4, 2):               # torn fingers of foam along the crest
            p, n = crest[i], crest[min(i + 1, len(crest) - 1)]; a = math.atan2(n[1] - p[1], n[0] - p[0]); up = a + math.pi / 2 if i < 95 else a - math.pi / 2 * 0.2; L = q.uniform(0.008, 0.021) * (0.6 + 0.6 * min(1, i / 90)); pts = [(p[0] + L * t * math.cos(up - 1.5 * t), p[1] + L * t * math.sin(up - 1.5 * t)) for t in np.linspace(0, 1, 7)]; draw(pts, 0.0058, foam, 0.95)
            for s in (-1, 1): e = pts[4]; draw([e, (e[0] + 0.0055 * math.cos(up - 1.2 + s * 0.9), e[1] + 0.0055 * math.sin(up - 1.2 + s * 0.9))], 0.0030, foam, 0.7)
            e = pts[-1]
            for _ in range(2): z = (e[0] + q.gauss(0.004, 0.010), e[1] + q.gauss(0.003, 0.009)); s = q.uniform(0.0006, 0.0021) * K; z = m(*z); d.ellipse([z[0] - s, z[1] - s, z[0] + s, z[1] + s], fill=foam)
    def draw(line, w, col, taper=0.6):
        n = len(line); L, Rr = [], []
        for i, p in enumerate(line):
            a, b = line[max(i - 1, 0)], line[min(i + 1, n - 1)]; u = math.hypot(b[0] - a[0], b[1] - a[1]) or 1e-9; nx, ny = -(b[1] - a[1]) / u, (b[0] - a[0]) / u; h = w / 2 * (1 - taper * abs(2 * i / max(n - 1, 1) - 0.7) ** 2 if taper < 0.9 else 1 - 0.85 * i / max(n - 1, 1)); h = max(h, 0.0002); L.append((p[0] + nx * h, p[1] + ny * h)); Rr.append((p[0] - nx * h, p[1] - ny * h))
        d.polygon([m(*p) for p in L + Rr[::-1]], fill=col)
    for i in range(6): y = 0.315 - i * 0.017; draw([(x, y + 0.0035 * math.sin(x * 14 + i * 1.3)) for x in np.linspace(0.40 + 0.03 * i, 0.77 - 0.015 * i, 40)], 0.0011, "#3a4764")
    wave(-0.10, 0.10, 0.46, 0.165, 0.038, 1); wave(0.28, 0.05, 0.42, 0.115, 0.027, 2); wave(0.56, 0.065, 0.34, 0.090, 0.022, 3)
    top = lambda x: 0.088 + 0.012 * math.sin(x * 9.5) + 0.0035 * math.sin(x * 27); d.polygon([m(x, top(x)) for x in np.linspace(-0.02, 0.82, 200)] + [m(0.82, -0.02), m(-0.02, -0.02)], fill="#1f2940")
    for k in range(17):                                     # the water in front
        y = 0.092 - k * 0.0062; draw([(x, y + 0.012 * math.sin(x * 9.5 + k * 0.10) + 0.0035 * math.sin(x * 27 + k * 0.25)) for x in np.linspace(-0.02 + r.uniform(0, 0.14), 0.82 - r.uniform(0, 0.14), 90)], r.uniform(0.0014, 0.0044), (foam, mid, foam, deep)[k % 4], 0.5)
    im = im.resize((W // 2, H // 2), Image.LANCZOS); write("print-waves-navy", {"about": "Desk mat with waves drawn in white ink on dark navy. One picture", "size_m": [0.80, 0.35], "roughness": 0.9, "normal_strength": 0.4}, color=cloth(im, 0.03, 0.7), normal=bumps(gaussian_filter(rng.standard_normal((H // 2, W // 2)), 0.9), 0.7))


def keys():
    """0.318 x 0.114 m. A compact keyboard: every key's place goes to shape.json, its letter into the picture."""
    rows = [[("esc", 1)] + [(f"F{i}", 1) for i in range(1, 13)] + [("ins", 1), ("del", 1), ("", 1)], [(c, 1) for c in "`1234567890-="] + [("\u2190", 2), ("home", 1)], [("tab", 1.5)] + [(c, 1) for c in "QWERTYUIOP[]"] + [("\\", 1.5), ("pgup", 1)], [("caps", 1.75)] + [(c, 1) for c in "ASDFGHJKL;'"] + [("enter", 2.25), ("pgdn", 1)], [("shift", 2.25)] + [(c, 1) for c in "ZXCVBNM,./"] + [("shift", 1.75), ("\u2191", 1), ("end", 1)], [("ctrl", 1.25), ("", 1.25), ("alt", 1.25), ("", 6.25), ("alt", 1), ("fn", 1), ("ctrl", 1), ("\u2190", 1), ("\u2193", 1), ("\u2192", 1)]]
    U = 0.0194; K = 9000; W, H = int(16.4 * U * K), int(5.9 * U * K); im = Image.new("RGB", (W, H), "#e3d5b8"); d = ImageDraw.Draw(im); font = lambda s: ImageFont.truetype("/usr/share/fonts/google-noto-vf/NotoSans[wght].ttf", s); out = []
    for j, row in enumerate(rows):
        x = 0.2
        for t, w in row:
            y = 0.2 + (5 - j) * 0.92; tan = len(t) > 1 or t in "\u2190\u2191\u2192\u2193" and t or (j == 5 and w < 2); tan = tan and not (t.startswith("F") and int(t[1:]) in (5, 6, 7, 8)); a, b = (x * U, y * U), ((x + w) * U, (y + 0.92) * U); col = "#8d6549" if tan else "#e3d5b8"; d.rectangle([a[0] * K, H - b[1] * K, b[0] * K, H - a[1] * K], fill=col); out.append([round(v, 5) for v in (*a, *b)] + [j]); q = "#f0e4cc" if tan else "#5b4133"; big = len(t) == 1
            if t in ("\u2190", "\u2191", "\u2192", "\u2193"):          # arrows, drawn
                c = (a[0] * K + 0.0068 * K, H - b[1] * K + 0.0062 * K); u = {"\u2190": (-1, 0), "\u2191": (0, -1), "\u2192": (1, 0), "\u2193": (0, 1)}[t]; g = 0.0020 * K; tip = (c[0] + u[0] * g, c[1] + u[1] * g); d.line([(c[0] - u[0] * g, c[1] - u[1] * g), tip], fill=q, width=int(0.0005 * K))
                for z in (-1, 1): d.line([tip, (tip[0] - u[0] * g * 0.7 + z * u[1] * g * 0.7, tip[1] - u[1] * g * 0.7 + z * u[0] * g * 0.7)], fill=q, width=int(0.0005 * K))
            elif t: d.text((a[0] * K + 0.0046 * K, H - b[1] * K + 0.0036 * K), t, fill=q, font=font(int(0.0056 * K) if big else int(0.0031 * K)))
            x += w
    s = [round(W / K, 5), round(H / K, 5)]; write("print-keys-cream", {"about": "Keycaps in cream and brown with their letters. One picture; shape.json has the place of every key in meters", "size_m": s, "roughness": 0.55}, {"size": s, "keys": out}, color=im.resize((W // 2, H // 2), Image.LANCZOS))


def gecko():
    """0.17 m sticker: a climbing gecko in red and blue panels with fine dark lines."""
    spine = [(0.050, 0.012), (0.040, 0.030), (0.046, 0.048), (0.066, 0.062), (0.082, 0.078), (0.092, 0.098), (0.096, 0.116), (0.100, 0.132)]; wid = [0.0015, 0.0035, 0.0055, 0.0088, 0.0135, 0.0150, 0.0110, 0.0085]; from numpy import interp
    t = np.linspace(0, 7, 80); s = [(float(interp(a, range(8), [p[0] for p in spine])), float(interp(a, range(8), [p[1] for p in spine]))) for a in t]; s = [(sum(p[0] for p in s[max(0, i - 5):i + 6]) / len(s[max(0, i - 5):i + 6]), sum(p[1] for p in s[max(0, i - 5):i + 6]) / len(s[max(0, i - 5):i + 6])) for i in range(80)]
    body = unary_union([Point(p).buffer(float(interp(a, range(8), wid))) for p, a in zip(s, t)]); head = Polygon([(0.086, 0.133), (0.089, 0.147), (0.0985, 0.1605), (0.1085, 0.1625), (0.1160, 0.1540), (0.1165, 0.1410), (0.110, 0.131)]).buffer(0.004).buffer(-0.001); legs, toes = [], []
    for a, b, c in (((0.088, 0.108), (0.060, 0.118), (0.040, 0.142)), ((0.100, 0.110), (0.126, 0.104), (0.142, 0.126)), ((0.070, 0.072), (0.046, 0.088), (0.020, 0.080)), ((0.084, 0.074), (0.112, 0.060), (0.122, 0.036))):
        legs += [LineString([a, b]).buffer(0.0062), LineString([b, c]).buffer(0.0050)]; g = math.atan2(c[1] - b[1], c[0] - b[0])
        for k in (-1.15, -0.55, 0, 0.55, 1.15): e = (c[0] + 0.0125 * math.cos(g + k), c[1] + 0.0125 * math.sin(g + k)); toes += [LineString([c, e]).buffer(0.0017), Point(e).buffer(0.0033)]
        toes.append(Point(c).buffer(0.0062))
    legs, toes = unary_union(legs), unary_union(toes); whole = unary_union([body, head, legs, toes]); edge = whole.buffer(0.0045).buffer(-0.0015).simplify(0.0002); edge = max(edge.geoms, key=lambda g: g.area) if edge.geom_type != "Polygon" else edge; K = 12000; n = int(0.17 * K); im = Image.new("RGB", (n, n), "#f1efea"); d = ImageDraw.Draw(im); m = lambda p: (p[0] * K, n - p[1] * K); red, blue, ink = "#bb2a26", "#28508f", "#1d1a20"
    def fill(g, c, w=0.0009):
        for q in (g.geoms if hasattr(g, "geoms") else [g]): d.polygon([m(p) for p in q.exterior.coords], fill=c); d.line([m(p) for p in q.exterior.coords], fill=ink, width=int(w * K), joint="curve")
    fill(whole, ink, 0.0016); fill(legs, blue); fill(toes, red); fill(body, red); side = unary_union([Point(p[0] + 0.012, p[1] - 0.006).buffer(0.0085) for p in s[38:66]]); fill(body.intersection(side), blue, 0.0006); fill(head, red); clip = body.buffer(-0.0006)
    for i in range(14, 80, 4):                             # fine net on the back
        p, q = s[i], s[min(i + 1, 79)]; g = math.atan2(q[1] - p[1], q[0] - p[0]) + math.pi / 2; l = LineString([(p[0] + 0.02 * k * math.cos(g) - 0.004 * abs(k) * math.cos(g - math.pi / 2), p[1] + 0.02 * k * math.sin(g) - 0.004 * abs(k) * math.sin(g - math.pi / 2)) for k in np.linspace(-1, 1, 9)]).intersection(clip)
        for z in (l.geoms if hasattr(l, "geoms") else [l]): d.line([m(p) for p in z.coords], fill=ink, width=int(0.00055 * K)) if len(getattr(z, "coords", [])) > 1 else None
    for o in (-0.45, 0, 0.45): d.line([m((p[0] + o * float(interp(a, range(8), wid)) * 1.1, p[1] - o * 0.004)) for p, a in zip(s[14:], t[14:])], fill=ink, width=int(0.0006 * K), joint="curve")
    for k in range(-3, 4): d.line([m((0.102, 0.134)), m((0.102 + 0.0050 * k, 0.1600 - 0.0010 * k * k))], fill=ink, width=int(0.0005 * K))
    for c in ((0.0945, 0.1500), (0.1130, 0.1505)): d.ellipse([*m((c[0] - 0.0042, c[1] + 0.0052)), *m((c[0] + 0.0042, c[1] - 0.0052))], fill="#e8b53a", outline=ink, width=int(0.0009 * K)); d.ellipse([*m((c[0] - 0.0012, c[1] + 0.0036)), *m((c[0] + 0.0012, c[1] - 0.0036))], fill=ink)
    write("decal-gecko", {"about": "Wall sticker of a climbing gecko in red and blue. One picture; shape.json is its outline in meters", "size_m": [0.17, 0.17], "roughness": 0.5}, {"outline": [[round(x, 5), round(y, 5)] for x, y in edge.exterior.coords[:-1]]}, color=im.resize((n // 2, n // 2), Image.LANCZOS))


def box():
    """0.26 x 0.40 m sheet. Lower half: the slipcase, a pixel meadow in greens. Upper: 14 spines in black with a colored band."""
    K = 5000; W, H = int(0.26 * K), int(0.40 * K); im = Image.new("RGB", (W, H), "#17171a"); d = ImageDraw.Draw(im); r = random.Random(3); c = 0.010 * K
    for j in range(int(0.20 * K / c)):
        for i in range(int(W / c) + 1):
            h = j * 0.010; hill = 0.085 + 0.035 * math.sin(i * 0.42) + 0.018 * math.sin(i * 1.1 + 1); col = (118, 172, 205) if h > hill else (84, 146, 58) if h > hill - 0.012 else (118, 84, 56) if h > hill - 0.045 else (96, 98, 100); k = r.uniform(0.82, 1.1); d.rectangle([i * c, H - (j + 1) * c, (i + 1) * c, H - j * c], fill=tuple(int(min(255, v * k)) for v in col))
    w = 0.26 / 14
    for i in range(14):
        x = i * w * K; d.rectangle([x, 0, x + w * K, 0.20 * K], fill="#19191c" if i % 2 else "#1e1e22"); d.rectangle([x, 0.028 * K, x + w * K, 0.046 * K], fill=("#7f2320", "#2f6b3a", "#2a4f86", "#8a5a1e", "#5b2f77", "#1f6d70", "#8b8b8d")[i % 7]); s = c * 0.32
        for a in range(3):
            for b in range(6):
                if r.random() < 0.55: d.rectangle([x + w * K / 2 + (a - 1.5) * s, 0.075 * K + b * s, x + w * K / 2 + (a - 0.5) * s, 0.075 * K + (b + 1) * s], fill="#c9c6bf")
        d.line([(x, 0), (x, 0.20 * K)], fill="#0c0c0e", width=5)
    write("print-book-box", {"about": "Spines of a book set and its slipcase with a landscape of little squares. One picture", "size_m": [0.26, 0.40], "roughness": 0.42}, color=im)


def plush():
    n = 1024; im = Image.new("L", (n * 3, n * 3), 90); d = ImageDraw.Draw(im); r = random.Random(1)
    for _ in range(42000):
        x, y, a, l, v = r.random() * n, r.random() * n, r.gauss(1.2, 0.7), r.uniform(14, 34), int(r.uniform(60, 255))
        for ox in (0, n, 2 * n):
            for oy in (0, n, 2 * n): d.line([(x + ox, y + oy), (x + ox + l * math.cos(a), y + oy + l * math.sin(a))], fill=v, width=3)
    h = gaussian_filter(np.asarray(im, float)[n:2 * n, n:2 * n] / 255, 0.9, mode="wrap"); N = bumps(h, 2.4); t = (h - h.mean()) / h.std()
    for name, col, w in (("plush-white", (232, 228, 220), "White"), ("plush-black", (33, 32, 34), "Black"), ("plush-yellow", (240, 205, 112), "Soft yellow"), ("plush-orange", (228, 126, 44), "Orange"), ("plush-gray-violet", (138, 128, 140), "Gray violet")): write(name, {"about": f"{w} short plush", "size_m": [0.10, 0.10], "roughness": 0.95, "normal_strength": 0.7, "sheen": 0.6}, color=np.array(col)[None, None] * (1 + 0.075 * t[..., None]), normal=N)


if __name__ == "__main__": cats(); waves(); keys(); gecko(); box(); plush()
