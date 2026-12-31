"""Surfaces of the bathrooms and the laundry, all made with code: paint, stone, porcelain, cloth, mats, bronze, wood.
    uv run --with numpy --with pillow --with scipy materials/paint-cabinet-teal/make.py [name ...]"""
import json, math, pathlib, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import scipy.ndimage as nd
from scipy.ndimage import gaussian_filter, map_coordinates
ROOT = pathlib.Path(__file__).resolve().parent.parent; ONLY = sys.argv[1:]; SRC = "made for this project (materials/paint-cabinet-teal/make.py)"
hexa = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])
def noise(rng, n, ax, ay=None, m=None):                     # soft noise that repeats; ax, ay: how many waves fit across
    m = m or n; X, Y = np.meshgrid(np.fft.fftfreq(n) * n, np.fft.fftfreq(m) * m); a = np.fft.ifft2(np.fft.fft2(rng.normal(size=(m, n))) * np.exp(-(X / ax) ** 2 - (Y / (ay or ax)) ** 2)).real; return a / a.std()
def ridge(a, w): return np.exp(-(a / w) ** 2)
def mix(a, b, k): a, b = (hexa(c) if isinstance(c, str) else np.asarray(c) for c in (a, b)); return a * (1 - k[..., None]) + b * k[..., None]
def warp(a, dx, dy): h, w = a.shape[:2]; y, x = np.mgrid[:h, :w]; f = lambda c: map_coordinates(c, [y + dy, x + dx], order=1, mode="wrap"); return f(a) if a.ndim == 2 else np.dstack([f(a[..., i]) for i in range(a.shape[2])])
def write(name, size, color=None, rough=None, height=None, **spec):
    """height in pixels: the normal map gets the true slope."""
    out = ROOT / name; out.mkdir(exist_ok=True); files = {}; put = lambda f, a, q=93: Image.fromarray((np.clip(a, 0, 1) * 255).round().astype(np.uint8)).save(out / f, quality=q)
    if color is not None: put("color.jpg", color); files["color"] = "color.jpg"
    if height is not None: gx, gy = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) / 2, (np.roll(height, -1, 0) - np.roll(height, 1, 0)) / 2; n = np.dstack([-gx, gy, np.ones_like(height)]); n /= np.linalg.norm(n, axis=2, keepdims=True); put("normal.jpg", n * 0.5 + 0.5, 95); files["normal"] = "normal.jpg"
    if rough is not None: put("roughness.jpg", rough); files["roughness"] = "roughness.jpg"
    (out / "material.json").write_text(json.dumps({"id": name, "source": SRC, "license": "Original work", **spec, "size_m": size, "files": files}, indent=2) + "\n"); print(name)
MAKE = {}
def made(f): MAKE[f.__name__.replace("_", "-")] = f; return f


@made
def paint_cabinet_teal():
    r = np.random.default_rng(1); n = 1024; brush = noise(r, n, 260, 5) * 0.6 + noise(r, n, 90, 3) * 0.5; peel = noise(r, n, 70)
    write("paint-cabinet-teal", [0.4, 0.4], mix("#243a47", "#294150", np.clip(0.5 + brush * 0.07 + noise(r, n, 5) * 0.14, 0, 1)), 0.5 + brush * 0.10 + noise(r, n, 9) * 0.10, brush * 0.10 + peel * 0.10, roughness=0.36, roughness_range=[0.26, 0.46], normal_strength=0.5)
@made
def paint_cabinet_white():
    r = np.random.default_rng(2); n = 1024; brush = noise(r, n, 240, 6) * 0.5; peel = noise(r, n, 80)
    out = dict(color="#ebe9e3", roughness=0.36, roughness_range=[0.28, 0.44], normal_strength=0.4); plain("paint-cabinet-white", [0.4, 0.4], 0.5 + brush * 0.10 + noise(r, n, 9) * 0.10, brush * 0.07 + peel * 0.12, out)
def plain(name, size, rough, height, spec):                  # one color from material.json, only roughness and relief from pictures
    write(name, size, None, rough, height, **{k: v for k, v in spec.items() if k != "color"}); f = ROOT / name / "material.json"; d = json.loads(f.read_text()); d["color"] = spec["color"]; f.write_text(json.dumps(d, indent=2) + "\n")
@made
def porcelain_white():
    r = np.random.default_rng(3); n = 512; plain("porcelain-white", [0.35, 0.35], 0.4 + noise(r, n, 6) * 0.14 + noise(r, n, 50) * 0.04, None, dict(color="#eceae4", roughness=0.08, roughness_range=[0.04, 0.14]))
@made
def enamel_appliance_white():
    r = np.random.default_rng(4); n = 512; plain("enamel-appliance-white", [0.3, 0.3], 0.5 + noise(r, n, 6) * 0.12, noise(r, n, 60) * 0.10, dict(color="#eceded", roughness=0.2, roughness_range=[0.14, 0.26], normal_strength=0.25))
@made
def acrylic_white():
    r = np.random.default_rng(5); n = 512; plain("acrylic-white", [0.4, 0.4], 0.5 + noise(r, n, 7) * 0.14, noise(r, n, 40) * 0.05, dict(color="#e9e7e1", roughness=0.24, roughness_range=[0.17, 0.33], normal_strength=0.3))


def flecks(rng, n, count, lo, hi, thin=0.6):                 # grains of crushed stone: small uneven polygons, value 0 to 1
    k = 2; im = Image.new("L", (n * k, n * k), 0); d = ImageDraw.Draw(im)
    for _ in range(count):
        x, y = rng.uniform(0, n * k, 2); s = k * rng.uniform(lo ** 0.5, hi ** 0.5) ** 2; a0 = rng.uniform(0, 6.3); q = rng.uniform(thin, 1); m = rng.integers(4, 7); pts = [(s * math.cos(t) * rng.uniform(0.7, 1.1), s * q * math.sin(t) * rng.uniform(0.7, 1.1)) for t in np.linspace(0, 6.283, m, endpoint=False)]
        for ox in (-n * k, 0, n * k):
            for oy in (-n * k, 0, n * k):
                if -20 < x + ox < n * k + 20 and -20 < y + oy < n * k + 20: d.polygon([(x + ox + u * math.cos(a0) - v * math.sin(a0), y + oy + u * math.sin(a0) + v * math.cos(a0)) for u, v in pts], fill=int(rng.uniform(110, 255)))
    return np.asarray(im.resize((n, n), Image.BOX), float) / 255
@made
def quartz_white_speckled():
    r = np.random.default_rng(6); n = 2048; c = mix("#eee9df", "#f3efe7", np.clip(0.5 + noise(r, n, 90) * 0.2 + noise(r, n, 400) * 0.2, 0, 1))
    c = mix(c, "#fbf9f4", flecks(r, n, 9000, 1.0, 4.5) * 0.55); c = mix(c, "#cfc3ad", flecks(r, n, 6500, 1.0, 4.2) * 0.85); c = mix(c, "#947a55", flecks(r, n, 6500, 1.0, 3.6)); c = mix(c, "#5c4f40", flecks(r, n, 1500, 0.9, 2.8))
    write("quartz-white-speckled", [0.6, 0.6], c, 0.4 + noise(r, n, 8) * 0.12 + noise(r, n, 200) * 0.05, roughness=0.17, roughness_range=[0.12, 0.24])
@made
def granite_black():
    r = np.random.default_rng(7); n = 2048; c = mix("#0b0c0d", "#121314", np.clip(0.5 + noise(r, n, 60) * 0.25 + noise(r, n, 300) * 0.2, 0, 1))
    c = mix(c, "#23262a", flecks(r, n, 15000, 0.8, 4.0) * 0.55); c = mix(c, "#3a3e43", flecks(r, n, 3800, 0.6, 2.4) * 0.6); c = mix(c, "#7d8389", flecks(r, n, 800, 0.5, 1.4) * 0.7)
    write("granite-black", [0.6, 0.6], c, 0.35 + noise(r, n, 7) * 0.12 + flecks(r, n, 4000, 0.8, 3) * 0.2, roughness=0.09, roughness_range=[0.05, 0.2])
@made
def marble_white_gray():
    r = np.random.default_rng(8); n = 1024; dx, dy = noise(r, n, 4) * 26, noise(r, n, 4) * 26; s = noise(r, n, 5, 34); t = noise(r, n, 12, 80); band = np.clip(noise(r, n, 2, 7) * 0.5 + 0.35, 0, 1); veins = ridge(s, 0.22) * band + 0.55 * ridge(t, 0.16) * band
    y, x = np.mgrid[:n, :n]; veins = np.clip(warp(veins, dx, dy), 0, 1); veins = np.roll(veins, 0); shear = map_coordinates(veins, [(y + x) % n, x], order=1, mode="wrap"); cloud = np.clip(0.4 + noise(r, n, 5) * 0.25 + noise(r, n, 30) * 0.08, 0, 1)
    c = mix(mix("#e2ddd7", "#cbc6c1", cloud), "#8a8788", np.clip(shear * 0.85, 0, 1)); c = mix(c, "#5f5b5b", np.clip(ridge(noise(r, n, 40, 60), 0.06) * shear, 0, 1) * 0.8)
    write("marble-white-gray", [0.45, 0.45], c, 0.4 + noise(r, n, 10) * 0.12, roughness=0.16, roughness_range=[0.1, 0.26])


def weave(n, m, across, up, r, uneven=0.25):                 # plain weave: height and shade of threads
    y, x = np.mgrid[:m, :n]; u, v = x / n * across, y / m * up; a = np.abs(np.sin(np.pi * u)) ** 0.7; b = np.abs(np.sin(np.pi * v)) ** 0.7; over = (np.floor(u) + np.floor(v)) % 2; h = np.where(over > 0, a * (0.6 + 0.4 * b), b * (0.6 + 0.4 * a)); return h * (1 + uneven * 0.3 * noise(r, n, across / 2, 6, m))
@made
def fabric_ogee_blue():
    """Staggered ogee cells that share their edges, with a small diamond at every joint. One tile holds two cells."""
    r = np.random.default_rng(9); W, H = 1108, 1448; k = 2; im = Image.new("L", (W * k, H * k), 0); d = ImageDraw.Draw(im); a, b = 0.122, 0.110; half = [(0, 1.0), (0.10, 0.86), (0.21, 0.755), (0.33, 0.675), (0.42, 0.640), (0.455, 0.640), (0.455, 0.575), (0.478, 0.53)]
    edge = half + [(0.5, 0.5)] + [(1 - x, 1 - y) for x, y in half[::-1]]; wide = int(0.058 * W * k); dot = lambda p: d.ellipse([p[0] - wide / 2, p[1] - wide / 2, p[0] + wide / 2, p[1] + wide / 2], fill=255)
    def draw(P): d.line(P, fill=255, width=wide, joint="curve"); dot(P[0]); dot(P[-1])
    for cx, cy in [(i + o, j + o) for i in (-1, 0, 1, 2) for j in (-1, 0, 1, 2) for o in (0, 0.5)]:           # cell middles; the lines run from the lower tip of one diamond to the upper tip of the next
        for sx in (-1, 1):
            for sy in (-1, 1): draw([((cx + sx * x * 0.5) * W * k, (cy + sy * (b + y * (0.5 - 2 * b))) * H * k) for x, y in edge])
        q = [(cx * W * k, (cy + 0.5 - b) * H * k), ((cx + a) * W * k, (cy + 0.5) * H * k), (cx * W * k, (cy + 0.5 + b) * H * k), ((cx - a) * W * k, (cy + 0.5) * H * k)]
        for u, v in zip(q, q[1:] + q[:1]): m = ((u[0] + v[0]) / 2, (u[1] + v[1]) / 2); c = (cx * W * k, (cy + 0.5) * H * k); draw([u, (m[0] * 0.93 + c[0] * 0.07, m[1] * 0.93 + c[1] * 0.07), v])
    line = np.asarray(im.resize((W, H), Image.LANCZOS), float) / 255; line = np.clip(warp(line, noise(r, W, 60, 60, H) * 0.7, noise(r, W, 60, 60, H) * 0.7), 0, 1)
    slub = noise(r, W, 5, 420, H) * 0.5 + noise(r, W, 14, 300, H) * 0.4; h = weave(W, H, 276, 362, r); shade = 1 + 0.030 * slub + 0.10 * (h - 0.7)
    write("fabric-ogee-blue", [0.13, 0.17], mix("#7e8a95", "#e0dbd9", line) * shade[..., None], 0.62 + slub * 0.04, h * 0.5 + line * 0.5 + slub * 0.12, roughness=0.62, normal_strength=0.55, translucency=0.22)
@made
def fabric_thread_slate():
    r = np.random.default_rng(26); n = 256; h = weave(n, n, 32, 32, r); write("fabric-thread-slate", [0.03, 0.03], hexa("#56616d") * (0.92 + 0.12 * h)[..., None], None, h, roughness=0.8, normal_strength=0.5)
@made
def fabric_canvas_white():
    r = np.random.default_rng(10); n = 1024; slub = noise(r, n, 4, 330) * 0.6 + noise(r, n, 12, 300) * 0.4; h = weave(n, n, 256, 256, r); y = np.mgrid[:n, :n][0]
    write("fabric-canvas-white", [0.12, 0.12], hexa("#e0ddd9") * (1 + 0.022 * slub + 0.08 * (h - 0.7))[..., None], None, h * 0.5 + slub * 0.15, roughness=0.7, normal_strength=0.55, translucency=0.3)
@made
def fabric_shower_liner():
    r = np.random.default_rng(11); n = 1024; y = np.mgrid[:n, :n][0]; ribs = 0.5 + 0.5 * np.sin(2 * np.pi * y / n * 40 + noise(r, n, 3, 3) * 0.5); rib = np.clip(ribs * 1.6 - 0.4, 0, 1) * (1 + 0.25 * noise(r, n, 12, 80)); h = weave(n, n, 200, 240, r)
    write("fabric-shower-liner", [0.12, 0.12], hexa("#dfe0e1") * (0.93 + 0.06 * rib + 0.05 * (h - 0.6))[..., None], None, rib * 2.0 + h * 0.4, roughness=0.6, normal_strength=0.6, translucency=0.35)


def terry(r, n, loops, depth=1.0):                           # cotton loops: many small soft bumps
    a = noise(r, n, loops) * 0.6 + noise(r, n, loops * 0.5) * 0.35; return np.tanh(a * 0.9) * depth
def towel(name, seed, color, ribs=0, **kw):
    r = np.random.default_rng(seed); n = 1024; h = terry(r, n, 150); x = np.mgrid[:n, :n][1]; cave = np.zeros((n, n))
    if ribs: w = 0.5 + 0.5 * np.cos(2 * np.pi * (x / n * ribs) + noise(r, n, 2, 3) * 0.2 + noise(r, n, 60) * 0.2); cave = np.clip(1 - w * 1.7, 0, 1); h = h * (1 - 0.7 * cave) - cave * 3.2
    c = hexa(color) * (1 + 0.055 * h.clip(-2, 2) * (0.5 if ribs else 1) + 0.010 * noise(r, n, 10) - 0.13 * cave)[..., None]
    write(name, [0.2, 0.2], c, None, h * 1.5, roughness=0.95, normal_strength=0.8, sheen=0.25, sheen_color="#fff4e6", sheen_roughness=0.6, **kw)
@made
def towel_ribbed_beige(): towel("towel-ribbed-beige", 12, "#c9b9a6", ribs=28)
@made
def towel_hem_beige():
    r = np.random.default_rng(27); n = 512; h = weave(n, n, 60, 90, r); write("towel-hem-beige", [0.06, 0.06], hexa("#cdbeaa") * (0.93 + 0.1 * h)[..., None], None, h * 1.5, roughness=0.9, normal_strength=0.6)
@made
def paper_tissue():
    r = np.random.default_rng(29); n = 512; y, x = np.mgrid[:n, :n]; dots = np.clip(np.sin(2 * np.pi * x / n * 16) * np.sin(2 * np.pi * y / n * 16) * 2.2 - 0.9, 0, 1); f = noise(r, n, 120); write("paper-tissue", [0.1, 0.1], hexa("#ebe9e5") * (1 - 0.03 * dots + 0.008 * f)[..., None], None, -dots * 2.2 + f * 0.35, roughness=0.95, normal_strength=0.5)
@made
def cardboard_gray():
    r = np.random.default_rng(30); n = 256; write("cardboard-gray", [0.1, 0.1], hexa("#a08d74") * (1 + 0.05 * noise(r, n, 40, 12))[..., None], None, None, roughness=0.9)
@made
def towel_terry_beige(): towel("towel-terry-beige", 13, "#cbb399")
@made
def towel_terry_white(): towel("towel-terry-white", 14, "#e4e0d8")


def mat(name, seed, a, b, w, h, seam, clouds, px=1400, **kw):
    """The whole mat in one picture, so that its nap is brushed differently all over and never repeats."""
    r = np.random.default_rng(seed); n = 2048; m = round(n * h / w); y, x = np.mgrid[:m, :n]; ex, ey = np.minimum(x, n - x) / n * w, np.minimum(y, m - y) / m * h; e = np.minimum(ex, ey)
    fuzz = noise(r, n, 420, 420, m) * 0.5 + noise(r, n, 160, 160, m) * 0.5; nap = np.tanh(clouds(r, n, m)); border = ridge(e - seam, 0.0028) if seam else 0 * e; k = np.clip(0.5 + nap * 0.42 + fuzz * 0.10, 0, 1)
    c = mix(a, b, k) * (1 - 0.35 * border)[..., None]; write(name, [w, h], c, None, fuzz * 0.9 - border * 6 + nap * 0.4, roughness=0.96, normal_strength=0.6, **kw)
@made
def mat_plush_charcoal():
    mat("mat-plush-charcoal", 15, "#2b3038", "#3b414b", 0.93, 0.61, 0.085, lambda r, n, m: noise(r, n, 7, 6, m) * 0.6 + noise(r, n, 24, 18, m) * 0.5, sheen=0.25, sheen_color="#878b94", sheen_roughness=0.5)
@made
def mat_velvet_gray():
    def clouds(r, n, m):
        a = noise(r, n, 4, 2.6, m) * 0.8 + noise(r, n, 11, 7, m) * 0.55 + noise(r, n, 34, 22, m) * 0.42 + noise(r, n, 90, 60, m) * 0.25; dark = np.clip(a - 0.55, 0, 3); return 0.74 - np.clip(dark * 0.75, 0, 0.75) + noise(r, n, 7, 5, m) * 0.10
    mat("mat-velvet-gray", 16, "#6b6766", "#a8a29e", 0.93, 0.55, 0.012, clouds, sheen=0.3, sheen_color="#cfc8c6", sheen_roughness=0.5)


@made
def metal_bronze_copper():
    r = np.random.default_rng(17); n = 1024; streak = noise(r, n, 40, 5); a, b = noise(r, n, 12), noise(r, n, 80); rub = np.clip(streak * 0.25 + a * 0.35 + noise(r, n, 4) * 0.3 - 0.35, 0, 1); c = mix("#2c211d", "#3a2a23", np.clip(0.5 + a * 0.2 + b * 0.1, 0, 1)); c = mix(c, "#6b4636", rub * 0.8)
    write("metal-bronze-copper", [0.2, 0.2], c, 0.45 + a * 0.12 - rub * 0.2, b * 0.08, roughness=0.34, roughness_range=[0.2, 0.5], metallic=0.75, normal_strength=0.2)
@made
def metal_chrome_brushed():                                  # large plates: chrome with a soft satin, streaks from polishing
    r = np.random.default_rng(22); n = 512; plain("metal-chrome-brushed", [0.2, 0.2], 0.5 + noise(r, n, 5, 150) * 0.12 + noise(r, n, 6) * 0.08, None, dict(color="#c9cbcd", roughness=0.2, roughness_range=[0.13, 0.28], metallic=1.0))
@made
def metal_nickel_brushed():
    r = np.random.default_rng(23); n = 512; plain("metal-nickel-brushed", [0.12, 0.12], 0.5 + noise(r, n, 4, 180) * 0.16, noise(r, n, 3, 200) * 0.12, dict(color="#b5afa6", roughness=0.27, roughness_range=[0.2, 0.36], metallic=1.0, normal_strength=0.3))
def hose(name, spec):                                        # wound metal strip: one ring every 3.2 mm along v
    r = np.random.default_rng(24); n = 512; y = np.mgrid[:n, :n][0]; t = (y / n * 16) % 1; h = np.sin(np.pi * t) ** 0.55; plain(name, [0.0512, 0.0512], 0.45 + 0.35 * (h < 0.45) + noise(r, n, 5) * 0.06, h * 11, spec)
@made
def hose_chrome_ribbed(): hose("hose-chrome-ribbed", dict(color="#b4b6b8", roughness=0.25, roughness_range=[0.14, 0.4], metallic=1.0))
@made
def hose_bronze_ribbed(): hose("hose-bronze-ribbed", dict(color="#2a211d", roughness=0.34, roughness_range=[0.22, 0.5], metallic=0.7))


@made
def metal_bronze_worn():
    """Dark bronze, rubbed to copper where hands touch it. u runs 0.1 m around a bar, copper at u=0 on its upper side. v runs 0.2 m along it, dark at both ends."""
    r = np.random.default_rng(41); n = 1024; y, x = np.mgrid[:n, :n] / n; around = np.minimum(x, 1 - x); along = np.sin(np.pi * (1 - y)) ** 1.4; a, b, s = noise(r, n, 9), noise(r, n, 60), noise(r, n, 26, 5)
    rub = np.clip(1.25 * np.exp(-(around / 0.125) ** 2) * along - 0.22 + a * 0.12 + s * 0.05, 0, 1); rub = rub * rub * (3 - 2 * rub); c = mix("#271d19", "#33261f", np.clip(0.5 + a * 0.2 + b * 0.1, 0, 1)); c = mix(c, "#80604c", rub * 0.8)
    write("metal-bronze-worn", [0.1, 0.2], c, 0.5 + a * 0.10 - rub * 0.22, b * 0.06, roughness=0.36, roughness_range=[0.2, 0.5], metallic=0.75, normal_strength=0.2)


def wood(name, seed, dark, mid, light, size, pores, spec, n=2048):
    """Straight, fine grain along u, with a few long cathedral waves. Stained: dark in the pores."""
    r = np.random.default_rng(seed); y, x = np.mgrid[:n, :n]; bend = noise(r, n, 1.0, 3) * 26 + noise(r, n, 2.5, 9) * 3; g = noise(r, n, 3, 90) * 0.6 + noise(r, n, 6, 260) * 0.5; g = warp(g, 0 * bend, bend); p = np.clip(noise(r, n, 34, 520) - 1.35, 0, 1.5) * pores; p = warp(p, 0 * bend, bend); tone = noise(r, n, 2, 6)
    k = np.clip(0.5 + g * 0.22 + tone * 0.14, 0, 1); c = np.where((k < 0.5)[..., None], mix(dark, mid, k * 2), mix(mid, light, k * 2 - 1)) * (1 - 0.35 * np.clip(p, 0, 1))[..., None]
    write(name, [size, size], c, 0.45 + g * 0.07 + p * 0.2 + noise(r, n, 7) * 0.06, g * 0.15 - p * 0.8, **spec)
@made
def wood_brown_black(): wood("wood-brown-black", 19, "#251712", "#2e1d18", "#37241e", 0.8, 0.45, dict(roughness=0.38, roughness_range=[0.24, 0.56], normal_strength=0.5))
@made
def wood_cherry_dark(): wood("wood-cherry-dark", 20, "#23130f", "#2b1814", "#341f19", 0.8, 0.35, dict(roughness=0.32, roughness_range=[0.2, 0.46], normal_strength=0.4))


@made
def wood_cherry_rubbed():                                    # edges that the finisher rubbed through to a lighter red
    wood("wood-cherry-rubbed", 24, "#43261d", "#4f2e23", "#5d392c", 0.8, 0.4, dict(roughness=0.32, roughness_range=[0.2, 0.46], normal_strength=0.3))
def blades(name, colors, seed, size):                              # 4 narrow leaves side by side, tips up, with a pale middle rib
    w, h = 64, 512; C, G = np.zeros((h, w * 4, 3)), np.zeros((h, w * 4))
    for k in range(4):
        r = np.random.default_rng(seed + k); y, x = np.mgrid[0:h, 0:w].astype(float); x = x / w * 2 - 1; y = 1 - y / h; q = nd.gaussian_filter(r.normal(size=(h, w)), 12); q /= q.std(); f = nd.gaussian_filter(r.normal(size=(h, w)), (24, 0.8)); f /= f.std(); a, b, c = colors[k]
        g = mix(a, b, np.clip(y * 1.1 + 0.12 * q, 0, 1)); g = mix(g, c, np.exp(-(x / 0.13) ** 2) * 0.55 * (1 - y * 0.5)); g = g * (1 + 0.05 * f + 0.10 * (x > 0) - 0.05)[..., None]; C[:, k * w:k * w + w] = g; G[:, k * w:k * w + w] = 0.45 + 0.08 * q + 0.05 * f
    write(name, size, np.clip(C, 0, 1), G, None, roughness=0.42, roughness_range=[0.3, 0.58], translucency=0.25)
@made
def leaf_faux_light(): blades("leaf-faux-light", [("#4c6a2c", "#86a552", "#a5bd74"), ("#567531", "#93b05c", "#aec47e"), ("#456128", "#7a9a49", "#97b16a"), ("#3f5727", "#5f7d3a", "#86a25c")], 70, [0.012, 0.0165])
@made
def leaf_faux_dark(): blades("leaf-faux-dark", [("#2f4726", "#4d6f3a", "#789463"), ("#355029", "#587c42", "#849f6b"), ("#294022", "#436334", "#6c885a"), ("#33492a", "#5a7a42", "#86a06b")], 80, [0.027, 0.029])


@made
def paint_ledge_black(): r = np.random.default_rng(33); plain("paint-ledge-black", [0.3, 0.3], 0.5 + noise(r, 512, 8) * 0.12, noise(r, 512, 4, 60) * 0.10, dict(color="#1a1817", roughness=0.36, roughness_range=[0.28, 0.46], normal_strength=0.25))
@made
def metal_mirror_bevel(): r = np.random.default_rng(34); plain("metal-mirror-bevel", [0.2, 0.2], 0.5 + noise(r, 256, 6) * 0.1, None, dict(color="#eef1f0", roughness=0.04, roughness_range=[0.02, 0.06], metallic=1.0))
@made
def plastic_bracket_clear(): r = np.random.default_rng(35); plain("plastic-bracket-clear", [0.2, 0.2], 0.5 + noise(r, 256, 6) * 0.1, None, dict(color="#b9bab8", roughness=0.16, roughness_range=[0.1, 0.24], translucency=0.6))
@made
def wood_shelf_walnut_dark(): wood("wood-shelf-walnut-dark", 27, "#291b16", "#38261f", "#4a342a", 0.6, 1.0, dict(roughness=0.52, roughness_range=[0.38, 0.68], normal_strength=0.6))
@made
def metal_bronze_black(): r = np.random.default_rng(44); plain("metal-bronze-black", [0.2, 0.2], 0.5 + noise(r, 512, 7) * 0.12, noise(r, 512, 50) * 0.05, dict(color="#1b1614", roughness=0.27, roughness_range=[0.18, 0.4], metallic=0.6, normal_strength=0.2))
@made
def glass_lid_smoke(): r = np.random.default_rng(45); plain("glass-lid-smoke", [0.4, 0.4], 0.5 + noise(r, 256, 5) * 0.12, None, dict(color="#474d50", roughness=0.07, roughness_range=[0.04, 0.12]))
@made
def metal_silver_satin():                                    # painted silver of appliance consoles, finely brushed across
    r = np.random.default_rng(46); n = 1024; b = noise(r, n, 3, 260); a = noise(r, n, 5); write("metal-silver-satin", [0.3, 0.3], mix("#a9acae", "#b8bbbc", np.clip(0.5 + b * 0.18 + a * 0.08, 0, 1)), 0.45 + b * 0.10 + a * 0.05, b * 0.08, roughness=0.36, roughness_range=[0.26, 0.48], metallic=0.4, normal_strength=0.2)
@made
def metal_sign_brown(): r = np.random.default_rng(47); n = 512; a = noise(r, n, 9); write("metal-sign-brown", [0.15, 0.15], mix("#332924", "#4b3e36", np.clip(0.5 + a * 0.2 + noise(r, n, 40) * 0.12, 0, 1)), 0.5 + a * 0.12, noise(r, n, 60) * 0.12, roughness=0.55, roughness_range=[0.42, 0.7], metallic=0.35, normal_strength=0.3)
@made
def print_appliance_gray(): r = np.random.default_rng(48); plain("print-appliance-gray", [0.1, 0.1], 0.5 + noise(r, 256, 5) * 0.1, None, dict(color="#6c7072", roughness=0.5, roughness_range=[0.42, 0.58]))
@made
def glass_frosted_white(): r = np.random.default_rng(49); plain("glass-frosted-white", [0.2, 0.2], 0.5 + noise(r, 512, 6) * 0.10 + noise(r, 512, 60) * 0.06, None, dict(color="#f4f1ea", roughness=0.42, roughness_range=[0.34, 0.5], translucency=0.5))
@made
def leaf_faux_red(): blades("leaf-faux-red", [("#5a0f16", "#a01c25", "#b93a3c"), ("#6b1118", "#b3242b", "#c8494a"), ("#4d0c13", "#8f1820", "#a93236"), ("#6a141a", "#a8262c", "#c04a46")], 90, [0.016, 0.014])
@made
def leaf_faux_purple(): blades("leaf-faux-purple", [("#34214f", "#5e418d", "#8a6cb0"), ("#3d285c", "#6b4c9a", "#987cba"), ("#2d1c46", "#523880", "#7a5da2"), ("#452e60", "#74549f", "#9f84bf")], 95, [0.016, 0.014])
@made
def leaf_faux_round(): blades("leaf-faux-round", [("#4d6b38", "#7d9c5b", "#a3bd82"), ("#567541", "#8aa868", "#adc48e"), ("#45612f", "#6e8d4e", "#94af75"), ("#5d7b49", "#91ad72", "#b3c896")], 99, [0.026, 0.0105])
@made
def paint_bronze_satin():                                    # picture and mirror frames: dark brown with a soft metal shine, brushed along v
    r = np.random.default_rng(43); n = 1024; a, b = noise(r, n, 6), noise(r, n, 5, 170); write("paint-bronze-satin", [0.4, 0.4], mix("#2b1f1a", "#3d2d25", np.clip(0.5 + a * 0.18 + b * 0.12, 0, 1)), 0.45 + a * 0.10 + b * 0.06, b * 0.10, roughness=0.36, roughness_range=[0.26, 0.48], metallic=0.3, normal_strength=0.25)
@made
def plastic_red_gloss(): r = np.random.default_rng(31); plain("plastic-red-gloss", [0.2, 0.2], 0.5 + noise(r, 256, 8) * 0.12, None, dict(color="#8f1519", roughness=0.24, roughness_range=[0.18, 0.3]))
@made
def ceramic_white_satin(): r = np.random.default_rng(32); plain("ceramic-white-satin", [0.15, 0.15], 0.5 + noise(r, 512, 9) * 0.12, noise(r, 512, 40) * 0.12, dict(color="#e7e6e2", roughness=0.33, roughness_range=[0.26, 0.42], normal_strength=0.3))
def soap(name, color, **kw): plain(name, [0.2, 0.2], 0.4 + noise(np.random.default_rng(28), 256, 5) * 0.12, None, dict(color=color, roughness=0.07, roughness_range=[0.04, 0.12], translucency=0.3))
@made
def glass_soap_red(): soap("glass-soap-red", "#8e1418")
@made
def glass_soap_plum(): soap("glass-soap-plum", "#8a5a7c")
@made
def glass_soap_amber(): soap("glass-soap-amber", "#9c5a47")
def label(name, base, ink, seed):                            # invented: a sprig, a frame, two plain words
    from PIL import ImageFont
    import subprocess
    path = subprocess.run(["fc-match", "-f", "%{file}", "serif"], capture_output=True, text=True).stdout; font = lambda s: ImageFont.truetype(path, s)
    W, H = 512, 768; im = Image.new("L", (W, H), 0); d = ImageDraw.Draw(im); d.rounded_rectangle([26, 26, W - 26, H - 26], 26, outline=255, width=4); d.line([(W / 2, 330), (W / 2, 110)], fill=255, width=5)
    for i in range(7):
        y = 310 - i * 30; q = 62 - i * 6
        for sx in (-1, 1): d.polygon([(W / 2, y), (W / 2 + sx * q * 0.55, y - q * 0.62), (W / 2 + sx * q, y - q * 0.7), (W / 2 + sx * q * 0.75, y - q * 0.25)], fill=255)
    for t, y, s in (("garden", 400, 74), ("hand soap", 500, 52)): f = font(s); w = d.textlength(t, font=f); d.text(((W - w) / 2, y), t, font=f, fill=255)
    d.line([(150, 600), (W - 150, 600)], fill=255, width=3); f = font(30); t = "with olive oil"; d.text(((W - d.textlength(t, font=f)) / 2, 630), t, font=f, fill=255)
    a = np.asarray(im, float) / 255; write(name, [0.04, 0.06], mix(base, ink, a), None, None, roughness=0.3)
@made
def label_soap_red(): label("label-soap-red", "#841216", "#d8b27a", 1)
@made
def label_soap_plum(): label("label-soap-plum", "#6d3f63", "#e6dce0", 2)
@made
def label_soap_amber(): label("label-soap-amber", "#eee4d4", "#7a3a26", 3)


if __name__ == "__main__":
    for k, f in MAKE.items():
        if not ONLY or k in ONLY: f()
