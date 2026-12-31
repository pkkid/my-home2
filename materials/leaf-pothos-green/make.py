"""Leaves of the houseplants in the nook, and the pots with a relief. Every leaf material holds four different leaves, two by two, stem at the bottom.

    uv run -q --with pillow --with numpy --with scipy materials/leaf-pothos-green/make.py
"""
import json, math, pathlib
import numpy as np
from PIL import Image
from scipy import ndimage as nd
HERE = pathlib.Path(__file__).resolve().parents[1]; N = 768
to = lambda c: np.where(c <= 0.04045, c / 12.92, ((np.maximum(c, 0) + 0.055) / 1.055) ** 2.4); back = lambda c: np.where(c <= 0.0031308, c * 12.92, 1.055 * np.clip(c, 0.0031308, None) ** (1 / 2.4) - 0.055)
rgb = lambda h: to(np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])); mix = lambda a, b, t: a + (b - a) * np.clip(t, 0, 1)[..., None]
def noise(r, s, shape=(N, N)): a = nd.gaussian_filter(r.normal(size=shape), s, mode="reflect"); return a / a.std()
def normal(h, k): gy, gx = np.gradient(h); n = np.stack([-gx * k, gy * k, np.ones_like(h)], -1); return n / np.linalg.norm(n, axis=2, keepdims=True) * 0.5 + 0.5
jpg = lambda a, p, q=92: Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(p, quality=q)
V, U = np.mgrid[0:N, 0:N].astype(float); U = (U + 0.5) / N * 2 - 1; V = 1 - (V + 0.5) / N; A = np.abs(U)          # U: -1 to 1 across, V: 0 stem to 1 tip


def save(mid, spec, cells=None, color=None, nrm=None, rough=None):
    out = HERE / mid; out.mkdir(exist_ok=True); files = {}
    if cells: color, nrm, rough = (np.concatenate([np.concatenate([cells[0][k], cells[1][k]], 1), np.concatenate([cells[2][k], cells[3][k]], 1)], 0) for k in range(3))
    if color is not None: jpg(back(color), out / "color.jpg"); files["color"] = "color.jpg"
    if nrm is not None: jpg(nrm, out / "normal.jpg", 90); files["normal"] = "normal.jpg"
    if rough is not None: jpg(rough, out / "roughness.jpg", 88); files["roughness"] = "roughness.jpg"
    (out / "material.json").write_text(json.dumps({"id": mid, "source": "drawn by materials/leaf-pothos-green/make.py", "license": "made for this project", **spec, "files": files}, indent=2) + "\n"); print(mid)


def veins(count, lean, bend, width):                           # side veins that leave the midrib and curve toward the tip: 1 on a vein, 0 between; and the place between two veins
    q = (V - lean * A - bend * A ** 2) * count; d = np.abs(q - np.round(q)) / count; return np.exp(-(d / width) ** 2) * np.clip(1.15 - A, 0, 1), q
rib = lambda w: np.exp(-(A / (w * (1.25 - V))) ** 2)
ONE = np.ones((N, N, 3))


def pothos():
    out = []
    for i in range(4):
        r = np.random.default_rng(20 + i); v, q = veins(9 + i % 2, 0.42, 0.22, 0.0045); big, small = noise(r, 60), noise(r, 5); c = mix(ONE * rgb("#2f5a24"), rgb("#4d7c33"), 0.42 + 0.22 * big + 0.05 * small); c = mix(c, rgb("#8fae58"), v * 0.34); c = mix(c, rgb("#a4bd6c"), rib(0.022) * 0.75)
        streak = nd.rotate(noise(r, (30, 6), (N * 2, N * 2)), 35, reshape=False)[N // 2:N // 2 + N, N // 2:N // 2 + N]; streak = np.where(U > 0, streak, streak[:, ::-1]); c = mix(c, rgb("#a9ba62"), np.clip(streak - 1.45, 0, 1) * (0.55 if i % 2 else 0.25)); c = mix(c, rgb("#8a9a4a"), np.clip((A - 0.97) / 0.03, 0, 1) * 0.4)
        h = -1.6 * v - 2.0 * rib(0.02) + 0.5 * np.cos(q * 2 * np.pi) * 0.5 + 0.10 * small; out.append((c, normal(nd.gaussian_filter(h, 1.6), 1.6), 0.36 + 0.05 * big + 0.08 * v))
    save("leaf-pothos-green", {"size_m": [0.15, 0.185], "roughness_range": [0.28, 0.50], "normal_strength": 0.6, "translucency": 0.22, "texels_per_m": 8000}, out)


def zz():
    out = []
    for i in range(4):
        r = np.random.default_rng(40 + i); v, q = veins(12, 0.6, 0.3, 0.004); big, small = noise(r, 70), noise(r, 4); c = mix(ONE * rgb("#16301a"), rgb("#2c4f24"), 0.40 + 0.20 * big + 0.03 * small + 0.12 * i / 3); c = mix(c, rgb("#5e7f3e"), rib(0.030) * 0.6); c = mix(c, rgb("#33592c"), v * 0.18); out.append((c, normal(nd.gaussian_filter(-1.8 * rib(0.03) - 0.4 * v, 2), 1.6), 0.22 + 0.04 * big))
    save("leaf-zz", {"size_m": [0.05, 0.12], "roughness_range": [0.16, 0.36], "normal_strength": 0.5, "translucency": 0.08, "texels_per_m": 14000}, out)


def paddle():
    out = []
    for i in range(4):
        r = np.random.default_rng(60 + i); v, q = veins(34, 0.20, 0.10, 0.0030); f, _ = veins(110, 0.20, 0.10, 0.0016); big = noise(r, 80); band = nd.gaussian_filter1d(r.normal(size=60), 0.8)[np.clip(((V - 0.2 * A - 0.1 * A ** 2 + 0.4) * 34).astype(int), 0, 59)]
        c = mix(ONE * rgb("#2b5524"), rgb("#4a7a35"), 0.42 + 0.18 * big + 0.10 * band); c = mix(c, rgb("#7fa052"), v * 0.30 + f * 0.10); c = mix(c, rgb("#a9bf74"), np.exp(-(A / (0.05 * (1.15 - V))) ** 2) * 0.9); h = 0.5 * np.cos(q * 2 * np.pi) - 0.9 * v - 0.3 * f - 2.4 * rib(0.05); out.append((c, normal(nd.gaussian_filter(h, 1.2), 1.4), 0.38 + 0.05 * big + 0.05 * v))
    save("leaf-paddle", {"size_m": [0.26, 0.60], "roughness_range": [0.28, 0.50], "normal_strength": 0.6, "translucency": 0.25, "texels_per_m": 4000}, out)


def prayer():
    out = []
    for i in range(4):
        r = np.random.default_rng(80 + i); v, q = veins(8, 0.30, 0.20, 0.008); big, small = noise(r, 50), noise(r, 4); c = mix(ONE * rgb("#557f41"), rgb("#729c52"), 0.4 + 0.22 * big + 0.05 * small)
        between = 0.5 + 0.5 * np.cos((q - 0.5) * 2 * np.pi); blot = np.clip((between - 0.36) * 4, 0, 1) * np.clip((A - 0.10 - 0.02 * small) * 14, 0, 1) * np.clip((0.66 + 0.06 * big - A) * 9, 0, 1); c = mix(c, rgb("#2c4a2c"), blot * 0.92); c = mix(c, rgb("#b7cf8c"), v * 0.40); c = mix(c, rgb("#c3d79a"), rib(0.035) * 0.9); h = 0.7 * between - 0.8 * v - 1.6 * rib(0.03); out.append((c, normal(nd.gaussian_filter(h, 2), 1.4), 0.50 + 0.04 * big))
    save("leaf-prayer", {"size_m": [0.11, 0.17], "roughness_range": [0.38, 0.62], "normal_strength": 0.6, "translucency": 0.22, "texels_per_m": 8000}, out)


def strap(mid, spec, dark, light, mid_, rough, seed, bands=None, spots=False, edge=None):
    out = []
    for i in range(4):
        r = np.random.default_rng(seed + i); fib = noise(r, (70, 1.6)); big = noise(r, 60); c = mix(ONE * rgb(dark), rgb(light), 0.42 + 0.16 * fib + 0.18 * big + (i - 1.5) * 0.05); h = 0.35 * fib - 1.2 * rib(0.04) * (mid_ is not None)
        if bands: w = nd.gaussian_filter(r.normal(size=(N, N)), (7, 60)); w = w / w.std(); c = mix(c, rgb(bands), np.clip(w * 0.6 - 0.05, 0, 0.62))
        if mid_: c = mix(c, rgb(mid_), rib(0.045) * 0.55)
        if edge: c = mix(c, rgb(edge), np.clip((A - 0.90) / 0.06 + 0.25 * noise(r, (30, 3)), 0, 1) * (A > 0.8))
        if spots:
            for _ in range(190):
                a, b = r.uniform(0, N, 2); R = r.uniform(3, 7); y0, y1, x0, x1 = int(max(0, b - 9)), int(min(N, b + 9)), int(max(0, a - 22)), int(min(N, a + 22)); yy, xx = np.mgrid[y0:y1, x0:x1]; k = np.clip(1.5 - np.hypot((xx - a) / (R * 2.4), (yy - b) / (R * 0.8)), 0, 1); c[y0:y1, x0:x1] = mix(c[y0:y1, x0:x1], rgb("#c9d3b4"), k * 0.75); h[y0:y1, x0:x1] += 2.2 * k
        out.append((c, normal(nd.gaussian_filter(h, 1.0), 1.0), rough + 0.05 * big))
    save(mid, spec, out)


def canes():
    M = 512; r = np.random.default_rng(3); y = np.arange(M)[:, None] / M; c = mix(np.ones((M, M, 3)) * rgb("#cfd0ae"), rgb("#8f9f62"), 0.35 + 0.18 * noise(r, (60, 6), (M, M))); ring = np.zeros((M, 1)); h = np.zeros((M, M))
    for p in (0.08, 0.41, 0.74): d = np.abs(y - p); ring = np.maximum(ring, np.exp(-(d / 0.012) ** 2)); c = mix(c, rgb("#e6e2cd"), np.exp(-((y - p - 0.035) / 0.022) ** 2) * 0.6 * np.ones((M, M)))
    c = mix(c, rgb("#5d4c33"), ring * (0.8 + 0.1 * noise(r, 6, (M, M)))); save("cane-bamboo", {"size_m": [0.04, 0.10], "roughness": 0.45, "normal_strength": 0.6, "texels_per_m": 5000}, color=c, nrm=normal(np.repeat(nd.gaussian_filter1d(ring, 4, axis=0) * 5, M, 1), 1.0))


def dimple():                                                  # small raised diamonds, black glaze with worn, lighter edges
    M = 512; y, x = np.mgrid[0:M, 0:M] / M; r = np.random.default_rng(4); n = 4; a, b = (x * n + y * n) % 1, (x * n - y * n) % 1; d = np.minimum(np.minimum(a, 1 - a), np.minimum(b, 1 - b)); h = np.clip(d / 0.30, 0, 1); h = h * h * (3 - 2 * h); c = mix(np.ones((M, M, 3)) * rgb("#151517"), rgb("#8f9093"), np.clip(1 - d / 0.055, 0, 1) * 0.55); save("ceramic-black-dimple", {"size_m": [0.10, 0.16], "roughness_range": [0.14, 0.42], "normal_strength": 1.0, "texels_per_m": 4000}, color=c, nrm=normal(h * 17, 1.0), rough=np.clip(0.75 - 0.6 * h, 0, 1))


def carved():                                                  # 0.30 m high: bands of ticks, hatching, and plain matte glaze
    W, H = 1024, 1536; y, x = np.mgrid[0:H, 0:W].astype(float); v = 1 - y / H; u = x / W; r = np.random.default_rng(5); h = np.zeros((H, W)); inb = lambda a, b: np.clip(np.minimum(v - a, b - v) / 0.004, 0, 1)
    tick = lambda n, duty: np.clip((np.abs((u * n) % 1 - 0.5) - duty) * 14, 0, 1); h -= 7 * inb(0.80, 0.88) * (1 - tick(40, 0.16)); h -= 6 * inb(0.60, 0.73) * (1 - np.clip((np.abs(((u * 24 + np.abs(((v - 0.665) * 34) % 2 - 1) * 0.8) % 1) - 0.5) - 0.15) * 14, 0, 1)); h -= 7 * inb(0.44, 0.52) * (1 - tick(40, 0.16)); h -= 5 * inb(0.12, 0.36) * (1 - np.clip((np.abs((v * 60) % 1 - 0.5) - 0.17) * 12, 0, 1)) * (0.5 + 0.5 * np.clip(noise(r, (3, 30), (H, W)) + 0.8, 0, 1))
    for p in (0.90, 0.775, 0.745, 0.585, 0.54, 0.42, 0.38, 0.10): h -= 8 * np.exp(-((v - p) / 0.0035) ** 2)
    h = nd.gaussian_filter(h, 2.0, mode="wrap"); g = noise(r, 3, (H, W)); c = mix(np.ones((H, W, 3)) * rgb("#dcd8ce"), rgb("#a39a8b"), np.clip(-h / 9, 0, 1) * 0.55 + 0.05 * g + 0.04); save("ceramic-white-carved", {"size_m": [0.20, 0.30], "roughness": 0.72, "normal_strength": 1.0, "texels_per_m": 5120}, color=c, nrm=normal(h + 0.3 * g, 0.9))



def clay():
    r = np.random.default_rng(9); g = noise(r, 2, (512, 512)); b = noise(r, 40, (512, 512)); c = mix(np.ones((512, 512, 3)) * rgb("#6b4a35"), rgb("#7f5a42"), 0.4 + 0.2 * b + 0.08 * g); save("terracotta-brown", {"size_m": [0.20, 0.20], "roughness": 0.78, "normal_strength": 0.5, "texels_per_m": 2560}, color=c, nrm=normal(nd.gaussian_filter(g, 1, mode="wrap"), 0.5))



def slate():
    r = np.random.default_rng(10); g = noise(r, 3, (512, 512)); b = noise(r, (10, 60), (512, 512)); c = mix(np.ones((512, 512, 3)) * rgb("#56616d"), rgb("#7d8891"), 0.42 + 0.20 * b + 0.05 * g); save("glaze-slate", {"size_m": [0.18, 0.18], "roughness_range": [0.16, 0.34], "texels_per_m": 2800}, color=c, rough=0.4 + 0.15 * b)


pothos(); zz(); paddle(); prayer(); canes(); dimple(); carved(); clay(); slate()
strap("leaf-dracaena", {"size_m": [0.034, 0.26], "roughness_range": [0.30, 0.52], "normal_strength": 0.5, "translucency": 0.25, "texels_per_m": 6000}, "#355f29", "#64903f", "#9db46a", 0.40, 100)
strap("leaf-snake-plant", {"size_m": [0.12, 0.80], "roughness_range": [0.30, 0.55], "normal_strength": 0.5, "texels_per_m": 6000}, "#1c3522", "#3a5a36", None, 0.42, 120, bands="#7f9670", edge="#8f9a55")
strap("leaf-aloe", {"size_m": [0.05, 0.22], "roughness_range": [0.32, 0.55], "normal_strength": 0.7, "texels_per_m": 9000}, "#1d3a26", "#3b6440", None, 0.42, 140, spots=True)
strap("leaf-jade", {"size_m": [0.036, 0.054], "roughness_range": [0.24, 0.42], "normal_strength": 0.25, "translucency": 0.05, "texels_per_m": 14000}, "#3f6a35", "#6d9350", None, 0.32, 160, edge="#8a4a35")
