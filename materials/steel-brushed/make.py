"""Makes the hard surfaces of the kitchen: brushed stainless steel in two directions, cabinet paint, subway tile, and gold granite with dark specks.
    uv run --with numpy --with pillow --with scipy materials/steel-brushed/make.py
All patterns are made from filtered noise that wraps around, so they repeat without seams."""
import json, pathlib
import numpy as np
from PIL import Image
from scipy import ndimage as nd
ROOT = pathlib.Path(__file__).resolve().parents[1]; SRC = "made for this project (materials/steel-brushed/make.py)"


def noise(shape, sx, sy, seed):
    """Soft noise that wraps, blurred by sx and sy pixels, mean 0 and spread 1."""
    n = nd.gaussian_filter(np.random.default_rng(seed).standard_normal(shape), (sy, sx), mode="wrap"); return (n - n.mean()) / n.std()


def normal(h, strength):
    """OpenGL style bump directions from a height in pixels."""
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * strength / 2; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * strength / 2
    n = np.dstack([-gx, gy, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True); return n * 0.5 + 0.5


def save(mid, spec, **maps):
    d = ROOT / mid; d.mkdir(exist_ok=True)
    for k, a in maps.items(): Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(d / f"{k}.jpg", quality=93)
    (d / "material.json").write_text(json.dumps({"id": mid, "source": SRC, "license": "Original work", **spec, "files": {k: f"{k}.jpg" for k in maps}}, indent=2) + "\n")


def steel():
    s = (1024, 1024); fine = noise(s, 36, 0.55, 1) * 0.75 + noise(s, 90, 0.8, 2) * 0.3 + noise(s, 12, 0.5, 3) * 0.45; broad = noise(s, 220, 24, 4)
    rough = 0.5 + 0.05 * fine + 0.02 * broad; col = np.repeat((0.985 + 0.0035 * fine)[..., None], 3, 2); n = normal(fine, 0.055)
    base = {"color": "#c6c4c1", "metallic": 1.0, "roughness": 0.38, "roughness_range": [0.28, 0.5], "normal_strength": 0.5, "size_m": [0.5, 0.5], "texels_per_m": 2048}
    save("steel-brushed", {**base, "about": "Grain along u"}, color=col, normal=n, roughness=rough); save("steel-brushed-vertical", {**base, "turn": True, "about": "Grain along v on upright faces"}, color=col, normal=n, roughness=rough)


def paint():
    s = (1024, 1024); peel = noise(s, 9, 9, 11) * 0.5 + noise(s, 28, 5, 12) * 0.6; r = 0.5 + 0.12 * noise(s, 40, 40, 13) + 0.06 * noise(s, 30, 3, 14)
    c = np.ones((*s, 3)) * (0.985 + 0.006 * noise(s, 90, 90, 15))[..., None]
    save("paint-cabinet-kitchen", {"color": "#eeece6", "roughness": 0.34, "roughness_range": [0.25, 0.45], "normal_strength": 0.35, "size_m": [0.4, 0.4], "texels_per_m": 1024}, color=c, normal=normal(peel, 0.18), roughness=r)


def tile():
    """Eight by eight tiles, 152 x 76 mm with 2 mm grout, in running bond. Every tile sits a hair off true, so the reflections break up."""
    H, W = 1024, 2048; nx, ny = 8, 8; pw, ph = 0.1545, 0.0782; px = W / nx; py = H / ny; mm = px / (pw * 1000); mmy = py / (ph * 1000)
    y, x = np.mgrid[0:H, 0:W] + 0.5; row = np.floor(y / py).astype(int); xs = (x + (row % 2) * px / 2) % W; col = np.floor(xs / px).astype(int); u, v = xs % px, y % py
    edge = np.minimum(np.minimum(u, px - u) / mm, np.minimum(v, py - v) / mmy) - 1.0                    # millimeters inside the tile
    k = np.clip(edge / 0.35, 0, 1); face = np.clip(edge / 1.9, 0, 1); round_ = np.sqrt(np.clip(1 - (1 - face) ** 2, 0, 1)); rng = np.random.default_rng(5)
    tx, ty, tone, rt = (rng.standard_normal((ny, nx))[row, col] for _ in range(4))
    ripple = noise((H, W), 26, 26, 6) * 0.13 + noise((H, W), 70, 70, 7) * 0.35
    h = round_ * 1.0 * mm + k * (tx * 0.0028 * (u - px / 2) + ty * 0.0035 * (v - py / 2) + ripple * 0.9); h += (1 - k) * noise((H, W), 1, 1, 8) * 0.12
    glaze = np.array([0.955, 0.952, 0.94]) * (1 + 0.006 * tone + 0.004 * noise((H, W), 50, 50, 9))[..., None]; grout = np.array([0.66, 0.645, 0.62]) * (1 + 0.03 * noise((H, W), 2, 2, 10) + 0.03 * noise((H, W), 40, 40, 11))[..., None]
    c = glaze * k[..., None] + grout * (1 - k[..., None]); r = k * (0.09 + 0.012 * rt + 0.012 * noise((H, W), 30, 30, 12)) + (1 - k) * 0.85
    save("tile-subway-white", {"color": "#ffffff", "roughness": 0.1, "normal_strength": 1.0, "size_m": [nx * pw, ny * ph], "texels_per_m": 1650, "screen_reflections": False, "about": "White 3 x 6 in tile, running bond, 8 x 8 tiles. A course starts at v = 0"}, color=c, normal=normal(h, 1.0), roughness=r)


def granite():
    """Cream, tan, and gray feldspar grains that drift along u, thin gold rust lines, and dark brown specks of 1 to 7 mm."""
    N = 2048; size = 1.1; mm = N / size / 1000; rng = np.random.default_rng(21); s = (N, N)
    def grains(cell, seed, stretch=1.5):
        """Random tone per crystal: a wrapped nearest-point pattern with jagged borders."""
        from scipy.spatial import cKDTree
        r = np.random.default_rng(seed); n = int((N / (cell * mm)) ** 2 / stretch); p = r.random((n, 2)) * N; t = r.random(n)
        q = np.concatenate([p + (dx * N, dy * N) for dx in (-1, 0, 1) for dy in (-1, 0, 1)]); keep = (q[:, 0] > -60) & (q[:, 0] < N + 60) & (q[:, 1] > -60) & (q[:, 1] < N + 60); q, t = q[keep], np.tile(t, 9)[keep]
        yy, xx = np.mgrid[0:N, 0:N].astype(np.float32); xx = xx + 2.2 * noise(s, 3, 3, seed + 1); yy = yy + 2.2 * noise(s, 3, 3, seed + 2)
        _, i = cKDTree(q * (1 / stretch, 1)).query(np.dstack([xx / stretch, yy]).reshape(-1, 2), workers=-1); return t[i].reshape(s)
    big, mid, tiny = grains(7, 30), grains(3.2, 40), grains(1.3, 50); flow = noise(s, 150, 45, 60) * 0.6 + noise(s, 60, 16, 61) * 0.5 + noise(s, 24, 6, 62) * 0.3
    tone = 0.53 + 0.30 * (big - 0.5) + 0.30 * (mid - 0.5) + 0.26 * (tiny - 0.5) + 0.075 * flow
    stops = [(0.12, "#7d6a56"), (0.3, "#9b8469"), (0.45, "#b39b7c"), (0.6, "#c6b194"), (0.78, "#d3c4ab"), (1.0, "#dfd5c3")]
    hexes = np.array([[int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)] for _, h in stops]); c = np.dstack([np.interp(tone, [a for a, _ in stops], hexes[:, k]) for k in range(3)])
    gray = np.clip((grains(5, 70) - 0.72) * 4, 0, 1) * 0.35; c = c * (1 - gray[..., None]) + np.array([0.62, 0.59, 0.55]) * gray[..., None]
    gold = np.clip(noise(s, 40, 10, 80) * 0.7 + 0.3 * noise(s, 8, 4, 81) - 0.6, 0, 1)[..., None] * 0.14; c = c * (1 - gold) + np.array([0.66, 0.47, 0.27]) * gold
    line = np.exp(-(noise(s, 34, 13, 82) / 0.035) ** 2) * np.clip(noise(s, 60, 60, 83), 0, 1); c = c * (1 - 0.35 * line[..., None]) + np.array([0.45, 0.31, 0.2]) * 0.35 * line[..., None]
    c = nd.gaussian_filter(c, (0.7, 0.7, 0), mode="wrap")
    # specks: small ragged blots, more of them in bands, some in clusters
    dark = np.zeros(s); dens = np.clip(0.7 + 0.4 * noise(s, 120, 40, 90), 0.08, 1.6); n = int(size * size * 9500); pts = []
    while len(pts) < n:
        x, y = rng.integers(0, N, 2)
        if rng.random() < dens[y, x] / 1.6: pts.append((x, y))
    wob = noise(s, 2.2, 2.2, 91); R = 14; yy, xx = np.mgrid[-R:R + 1, -R:R + 1]
    for x, y in pts:
        r = (0.45 + 0.55 * rng.lognormal(0.12, 0.6)) * mm; r = min(r, 3.8 * mm); a = rng.normal(0, 0.45); e = rng.uniform(1.0, 2.1); ca, sa = np.cos(a), np.sin(a); ix, iy = (x + xx) % N, (y + yy) % N
        d = np.hypot((xx * ca + yy * sa) / e, -xx * sa + yy * ca) * np.sqrt(e) / r + wob[iy, ix] * 0.28; v = np.clip((1.05 - d) * r * 0.8, 0, 1) * rng.uniform(0.6, 1.0); dark[iy, ix] = np.maximum(dark[iy, ix], v)
    dc = np.array([0.15, 0.105, 0.085]) + 0.05 * grains(1.6, 95)[..., None] * np.array([1.2, 0.8, 0.6]); halo = nd.gaussian_filter(dark, 5, mode="wrap")[..., None] * 0.35; c = c * (1 - halo) + np.array([0.5, 0.37, 0.25]) * halo; c = c * (1 - dark[..., None]) + dc * dark[..., None]
    want = np.array([0.640, 0.570, 0.490]); c *= want / c.mean((0, 1)); r = 0.42 + 0.12 * noise(s, 60, 60, 96) + 0.16 * dark + 0.08 * (tiny - 0.5)
    save("granite-gold-speck", {"color": "#ffffff", "roughness": 0.12, "roughness_range": [0.05, 0.2], "normal_strength": 0.3, "size_m": [size, size], "texels_per_m": 1860, "screen_reflections": True, "about": "Polished granite, tan and gold with dark brown specks. Bands run along u"}, color=c, normal=normal(noise(s, 60, 60, 97) * 1.2 - dark * 0.25, 0.25), roughness=r)


def composite():
    """Dark granite composite, as in molded sinks: near black with fine gray flecks."""
    s = (1024, 1024); f = np.clip(noise(s, 1.3, 1.3, 31) - 1.5, 0, 1) * 0.10 + 0.012 * noise(s, 2.5, 2.5, 32); c = np.array([0.225, 0.215, 0.205]) + f[..., None]
    save("composite-sink-dark", {"color": "#ffffff", "roughness": 0.42, "normal_strength": 0.4, "size_m": [0.35, 0.35], "texels_per_m": 2048}, color=c, normal=normal(noise(s, 1.6, 1.6, 33), 0.12), roughness=0.42 + 0.05 * noise(s, 60, 60, 34) + 0.03 * noise(s, 2, 2, 35))


if __name__ == "__main__":
    import sys
    for f in sys.argv[1:] or ["steel", "paint", "tile", "granite", "composite"]: globals()[f]()
