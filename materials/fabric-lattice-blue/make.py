"""Curtain and chair cloth of the dining room, drawn by code, and a few plain painted and molded surfaces of the dining room and nook.

    uv run -q --with pillow --with numpy --with scipy materials/fabric-lattice-blue/make.py
"""
import json, math, pathlib
import numpy as np
from PIL import Image
from scipy import ndimage as nd
HERE = pathlib.Path(__file__).resolve().parents[1]
to = lambda c: np.where(c <= 0.04045, c / 12.92, ((np.maximum(c, 0) + 0.055) / 1.055) ** 2.4); back = lambda c: np.where(c <= 0.0031308, c * 12.92, 1.055 * np.clip(c, 0.0031308, None) ** (1 / 2.4) - 0.055)
rgb = lambda h: to(np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])); mix = lambda a, b, t: a + (b - a) * np.clip(t, 0, 1)[..., None]
def noise(r, shape, s): a = nd.gaussian_filter(r.normal(size=shape if isinstance(shape, tuple) else (shape, shape)), s, mode="wrap"); return a / a.std()
def normal(h, k): gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2 * k; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2 * k; n = np.stack([-gx, gy, np.ones_like(h)], -1); return n / np.linalg.norm(n, axis=2, keepdims=True) * 0.5 + 0.5
jpg = lambda a, p, q=93: Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(p, quality=q)


def save(mid, spec, color=None, nrm=None, rough=None):
    out = HERE / mid; out.mkdir(exist_ok=True); files = {}
    if color is not None: jpg(back(color), out / "color.jpg"); files["color"] = "color.jpg"
    if nrm is not None: jpg(nrm, out / "normal.jpg", 92); files["normal"] = "normal.jpg"
    if rough is not None: jpg(rough, out / "roughness.jpg", 90); files["roughness"] = "roughness.jpg"
    (out / "material.json").write_text(json.dumps({"id": mid, "source": "drawn by materials/fabric-lattice-blue/make.py", "license": "made for this project", **spec, "files": files}, indent=2) + "\n"); print(mid)


def weave(w, h, px):                                           # plain weave with uneven threads: height 0 to 1. px: pixels per thread
    r = np.random.default_rng(1); y, x = np.mgrid[0:h, 0:w].astype(float); nx, ny = round(w / px), round(h / px); u, v = x / w * nx, y / h * ny; over = (np.floor(u) + np.floor(v)) % 2
    a, b = np.abs(np.sin(np.pi * u)) ** 0.7, np.abs(np.sin(np.pi * v)) ** 0.7; tw, tf = r.normal(size=nx + 1)[np.floor(u).astype(int)], r.normal(size=ny + 1)[np.floor(v).astype(int)]
    return np.where(over > 0, a * (0.6 + 0.4 * b), b * (0.6 + 0.4 * a)), np.where(over > 0, tw, tf)


def lattice():                                                 # 0.21 by 0.24 m: two mirrored wavy lines in dark blue, crossed by the same lines in pale gray
    W, H = 1536, 1756; SX, SY = 0.21, 0.24; y, x = np.mgrid[0:H, 0:W].astype(float); x = x / W * SX; y = y / H * SY; r = np.random.default_rng(3)
    def lines(shift, width, soft=0.0006):
        best = np.zeros((H, W)); s = 2 * np.pi * (y / SY + shift); wave = np.sin(s) + 0.13 * np.sin(3 * s); slope = (np.cos(s) + 0.39 * np.cos(3 * s)) * 2 * np.pi / SY * 0.0415
        for k in range(-1, 4):
            c = (k + 0.5) * SX / 2 + (-1) ** k * 0.0415 * wave; d = np.abs(x - c) / np.sqrt(1 + slope ** 2); best = np.maximum(best, np.clip((width / 2 - d) / soft + 0.5, 0, 1))
        return best
    dark, pale = lines(0, 0.0150, 0.0011), lines(0.115, 0.047, 0.0011); h, tone = weave(W, H, 3.2)
    c = np.ones((H, W, 3)) * rgb("#c6c1ba"); c = mix(c, rgb("#858a92"), pale * 0.88); d = mix(np.ones((H, W, 3)) * rgb("#434a54"), rgb("#575f69"), pale * 0.55); c = c * (1 - dark[..., None]) + d * dark[..., None]
    fleck = noise(r, (H, W), (0.6, 2.4)); c *= (0.90 + 0.13 * h + 0.035 * tone + 0.03 * fleck)[..., None]; save("fabric-lattice-blue", {"size_m": [SX, SY], "roughness": 0.9, "normal_strength": 0.5, "texels_per_m": 4800, "sheen": 0.1, "sheen_color": "#c9d0d8", "sheen_roughness": 0.5, "translucency": 0.10}, c, normal(h + 0.3 * tone, 0.9))


def seats():
    n = 1024; r = np.random.default_rng(8); y, x = np.mgrid[0:n, 0:n] / n; h, tone = weave(n, n, 4); cells = 10
    # taupe: a small raised lattice of diamonds with a dot in each
    u, v = (x + y) * cells, (x - y) * cells; e = np.minimum(np.abs((u % 1) - 0.5), np.abs((v % 1) - 0.5)); line = np.clip((e - 0.405) / 0.04, 0, 1); line = np.clip((0.5 - e) / 0.5, 0, 1); rib = np.clip(1 - np.minimum(np.abs(((u + 0.5) % 1) - 0.5), np.abs(((v + 0.5) % 1) - 0.5)) / 0.11, 0, 1)
    c = mix(np.ones((n, n, 3)) * rgb("#45382f"), rgb("#7b6b5b"), rib * 0.75); dot = np.clip(1 - np.hypot((u % 1) - 0.5, (v % 1) - 0.5) / 0.17, 0, 1); c = mix(c, rgb("#2a2320"), np.clip(dot * 2, 0, 1) * 0.7); c *= (0.80 + 0.26 * h + 0.04 * tone)[..., None]
    save("fabric-seat-taupe", {"size_m": [0.14, 0.14], "roughness": 0.92, "normal_strength": 0.7, "texels_per_m": 4000, "sheen": 0.12, "sheen_color": "#9c8c7c", "sheen_roughness": 0.5}, c, normal(h + 2.2 * nd.gaussian_filter(rib, 2, mode="wrap"), 0.6))
    # rust: the same weave with small pale sprigs in staggered rows
    c = np.ones((n, n, 3)) * rgb("#6f3d34"); k = 8; row = np.floor(y * k * 2); px = ((x * k + 0.5 * (row % 2)) % 1) - 0.5; py = ((y * k * 2) % 1) - 0.5; py *= 0.5; sprig = np.zeros((n, n))
    for a in (0.0, 1.05, 2.1): sprig = np.maximum(sprig, np.clip(1 - np.hypot((px * math.cos(a) + py * math.sin(a)) / 0.17, (-px * math.sin(a) + py * math.cos(a)) / 0.045), 0, 1))
    s = np.clip(sprig * 2.5, 0, 1); c = mix(c, rgb("#b8948a"), s * 0.45); c *= (0.80 + 0.26 * h + 0.04 * tone + 0.03 * noise(r, n, 60))[..., None]
    save("fabric-seat-rust", {"size_m": [0.14, 0.14], "roughness": 0.92, "normal_strength": 0.7, "texels_per_m": 4000, "sheen": 0.12, "sheen_color": "#c08a74", "sheen_roughness": 0.5}, c, normal(h + 1.2 * nd.gaussian_filter(s, 2, mode="wrap"), 0.6))


def paints():
    n = 1024; r = np.random.default_rng(11); brush = noise(r, n, (1.3, 60)); wide = noise(r, n, (5, 160)); wood = noise(r, n, (2.2, 200))      # brush strokes along u, over wood grain that shows faintly
    h = 0.5 * brush + 0.9 * wide + 0.7 * wood; rough = np.clip(0.5 + 0.10 * brush + 0.08 * noise(r, n, 60), 0, 1)
    save("paint-navy-board", {"color": "#2a4256", "size_m": [0.6, 0.6], "roughness_range": [0.30, 0.50], "normal_strength": 0.5, "texels_per_m": 1200}, None, normal(h, 0.10), rough)
    save("paint-furniture-white", {"color": "#e4dfd2", "size_m": [0.5, 0.5], "roughness_range": [0.26, 0.44], "normal_strength": 0.35, "texels_per_m": 1200}, None, normal(h, 0.08), rough)
    save("paint-black-wood", {"color": "#1c1a19", "size_m": [0.5, 0.5], "roughness_range": [0.26, 0.50], "normal_strength": 0.6, "texels_per_m": 1200}, None, normal(h, 0.12), rough)
    f = noise(r, n, 2.2); g = noise(r, n, 9); c = np.ones((n, n, 3)) * rgb("#5c6063") * (1 + 0.05 * noise(r, n, 50) + 0.05 * g + 0.03 * f)[..., None]; save("metal-zinc-gray", {"size_m": [0.2, 0.2], "roughness_range": [0.34, 0.60], "metallic": 0.35, "normal_strength": 0.3, "texels_per_m": 2000}, c, normal(g, 0.08), np.clip(0.5 + 0.14 * g, 0, 1))


lattice(); seats(); paints()
