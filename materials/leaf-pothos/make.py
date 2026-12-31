"""Leaf, soil, and pottery materials of the small house plants, drawn by code.

    uv run -q --with pillow --with numpy --with scipy materials/leaf-pothos/make.py

Leaf pictures hold several leaves, stem end at the bottom of each cell. The picture is divided by the material color, so that thin leaves glow in the right green."""
import json, math, pathlib
import numpy as np
from PIL import Image
from scipy import ndimage as nd
HERE = pathlib.Path(__file__).resolve().parents[1]
to = lambda c: np.where(c <= 0.04045, c / 12.92, ((np.maximum(c, 0) + 0.055) / 1.055) ** 2.4); back = lambda c: np.where(c <= 0.0031308, c * 12.92, 1.055 * np.clip(c, 0.0031308, None) ** (1 / 2.4) - 0.055)
rgb = lambda h: to(np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]))
mix = lambda a, b, t: a + (b - a) * np.clip(t, 0, 1)[..., None]


def noise(r, n, s, wrap="nearest"): a = nd.gaussian_filter(r.normal(size=(n, n)), s, mode=wrap); return a / a.std()
def normal(h, k): gx, gy = np.gradient(h, axis=1) * k, np.gradient(h, axis=0) * k; n = np.stack([-gx, gy, np.ones_like(h)], -1); return n / np.linalg.norm(n, axis=2, keepdims=True) * 0.5 + 0.5


def save(mid, spec, color=None, nrm=None, rough=None):
    out = HERE / mid; out.mkdir(exist_ok=True); files = {}; tone = rgb(spec["color"]) if "color" in spec else 1.0
    if color is not None: Image.fromarray((np.clip(back(color / tone), 0, 1) * 255 + 0.5).astype(np.uint8)).save(out / "color.jpg", quality=93); files["color"] = "color.jpg"
    if nrm is not None: Image.fromarray((nrm * 255 + 0.5).astype(np.uint8)).save(out / "normal.jpg", quality=92); files["normal"] = "normal.jpg"
    if rough is not None: Image.fromarray((np.clip(rough, 0, 1) * 255 + 0.5).astype(np.uint8)).save(out / "roughness.jpg", quality=90); files["roughness"] = "roughness.jpg"
    (out / "material.json").write_text(json.dumps({"id": mid, "source": "drawn by materials/leaf-pothos/make.py", "license": "made for this project", **spec, "files": files}, indent=2) + "\n"); print(mid)


def pothos():                                                  # 2 by 2 leaves, 0.06 m each
    n = 512; C, N, R = np.zeros((1024, 1024, 3)), np.zeros((1024, 1024, 3)), np.zeros((1024, 1024))
    for k in range(4):
        r = np.random.default_rng(20 + k); y, x = np.mgrid[0:n, 0:n] / n; x = x * 2 - 1; y = 1 - y
        ax = np.abs(x); s = y - 0.42 * ax ** 1.1 + 0.02 * noise(r, n, 40); veins = np.abs(((s * 7.5) % 1) - 0.5) * 2; vein = np.clip((veins - 0.86) / 0.14, 0, 1) * np.clip(1.15 - ax * 1.1, 0, 1); mid = np.exp(-(x / 0.022) ** 2) * np.clip(1.2 - y, 0.2, 1)
        g = mix(rgb("#3f6a26"), rgb("#578536"), 0.5 + 0.28 * noise(r, n, 45)); g = mix(g, rgb("#2f5720"), np.clip(ax - 0.45, 0, 1) * 0.7)
        streak = nd.gaussian_filter(r.normal(size=(n, n)), (30, 9)); streak = nd.map_coordinates(streak / streak.std(), [(1 - s) * n * 0.9 % n, (x * 0.5 + 0.5) * n * 0.999], order=1, mode="wrap"); amount = (0.35, 0.95, 0.15, 0.6)[k]
        g = mix(g, rgb("#a9ba5c"), np.clip((streak - 1.75 + amount) * 3.0, 0, 1) * 0.78); g = mix(g, rgb("#8fa956"), vein * 0.32 + mid * 0.75); g *= (1 + 0.035 * noise(r, n, 1.4) + 0.05 * noise(r, n, 9))[..., None]
        h = -2.4 * mid * 3 - 2.0 * nd.gaussian_filter(vein, 3) + 1.6 * nd.gaussian_filter(1 - veins, 8) + 0.10 * noise(r, n, 2.2); a, b = divmod(k, 2); q = (slice(a * n, a * n + n), slice(b * n, b * n + n)); C[q], N[q], R[q] = g, normal(h, 0.16), 0.34 + 0.05 * noise(r, n, 12) + 0.08 * vein
    save("leaf-pothos", {"color": "#b9cb74", "size_m": [0.12, 0.12], "translucency": 0.22, "normal_strength": 0.8}, C, N, R)


def pilea():                                                   # 2 by 2 round leaves, 0.055 m each, stem joins above the lower edge
    n = 384; S = 2 * n; C, N, R = np.zeros((S, S, 3)), np.zeros((S, S, 3)), np.zeros((S, S))
    for k in range(4):
        r = np.random.default_rng(40 + k); y, x = np.mgrid[0:n, 0:n] / n; x = x * 2 - 1; y = 1 - y; cy = 0.36; d = np.hypot(x, (y - cy) * 2); an = np.arctan2(x, (y - cy) * 2) + 0.05 * noise(r, n, 40); lines = np.exp(-((((an / (2 * math.pi) * 9) % 1) - 0.5) / (0.022 + 0.018 / np.maximum(d * 3, 0.4))) ** 2) * np.clip(1.25 - d * 0.75, 0, 1)
        g = mix(rgb("#35602d"), rgb("#4c7a3a"), 0.5 + 0.3 * noise(r, n, 40)); g = mix(g, rgb("#6d9150"), lines * 0.45); g = mix(g, rgb("#c3cf97"), np.exp(-(d / 0.075) ** 2) * 0.95); g *= (1 + 0.03 * noise(r, n, 1.5) + (0.08, -0.06, 0.02, -0.1)[k])[..., None]
        h = -1.8 * nd.gaussian_filter(lines, 2) - 2 * np.exp(-(d / 0.09) ** 2) + 0.07 * noise(r, n, 2); a, b = divmod(k, 2); q = (slice(a * n, a * n + n), slice(b * n, b * n + n)); C[q], N[q], R[q] = g, normal(h, 0.16), 0.27 + 0.04 * noise(r, n, 14)
    save("leaf-pilea", {"color": "#c9d79c", "size_m": [0.11, 0.11], "translucency": 0.15, "normal_strength": 0.7}, C, N, R)


def succulent():                                               # 4 thick leaves side by side, 0.02 by 0.05 m, tips up
    w, h = 128, 512; C, R = np.zeros((h, w * 4, 3)), np.zeros((h, w * 4))
    for k in range(4):
        r = np.random.default_rng(60 + k); y, x = np.mgrid[0:h, 0:w].astype(float); x = x / w * 2 - 1; y = 1 - y / h; q = nd.gaussian_filter(r.normal(size=(h, w)), 14); q /= q.std(); f = nd.gaussian_filter(r.normal(size=(h, w)), 1); f /= f.std()
        g = mix(rgb("#a9c3a0"), rgb("#7ba584"), y * 1.15 + 0.15 * q); g = mix(g, rgb("#c3cfab"), np.clip(np.abs(x) - 0.72, 0, 1) * 1.6); g = mix(g, rgb(("#a98a6c", "#a3a07a", "#a7836c", "#a0ab82")[k]), np.clip((y - 0.90) / 0.09 + 0.1 * q, 0, 1) * 0.75); g = mix(g, rgb("#b9c9b4"), 0.14 + 0.05 * q); g *= (1 + 0.03 * f)[..., None]
        C[:, k * w:k * w + w] = g; R[:, k * w:k * w + w] = 0.46 + 0.05 * q
    save("leaf-succulent", {"color": "#ffffff", "size_m": [0.08, 0.05]}, C, None, R)


def stem():
    r = np.random.default_rng(3); n = 128; g = mix(rgb("#6f8f45"), rgb("#8aa65a"), 0.5 + 0.3 * noise(r, n, 10, "wrap")); save("stem-green", {"color": "#ffffff", "size_m": [0.05, 0.05], "roughness": 0.45}, g)


def soil():
    r = np.random.default_rng(9); n = 512; h = np.zeros((n, n)); col = np.zeros((n, n, 3)); yy, xx = np.mgrid[0:n, 0:n]; col[:] = rgb("#1d140e")
    for i in range(5200):                                      # crumbs of bark and earth, a few white grains
        cx, cy, a, b, t = r.random() * n, r.random() * n, r.uniform(2, 9), r.uniform(1.6, 5), r.random() * 3.14; m = int(max(a, b)) + 2; xs, ys = np.arange(int(cx) - m, int(cx) + m), np.arange(int(cy) - m, int(cy) + m); X, Y = np.meshgrid(xs - cx, ys - cy); u, v = X * math.cos(t) + Y * math.sin(t), -X * math.sin(t) + Y * math.cos(t); e = 1 - (u / a) ** 2 - (v / b) ** 2; sel = e > 0; ix = np.ix_(ys % n, xs % n); lev = i / 5200 * 3 + np.sqrt(np.maximum(e, 0)) * min(a, b) * 0.8; H = h[ix]; s = sel & (lev > H); white = i % 48 == 0
        c = rgb("#b9b2a2") if white else rgb("#3a281b") * r.uniform(0.45, 1.5); q = col[ix]; q[s] = (c * (0.55 + 0.45 * np.sqrt(np.maximum(e, 0)))[..., None])[s]; col[ix] = q; H[s] = lev[s]; h[ix] = H
    save("soil-potting", {"color": "#ffffff", "size_m": [0.12, 0.12], "roughness": 0.95}, col, normal(nd.gaussian_filter(h, 0.7, mode="wrap"), 0.5))


def pottery():
    r = np.random.default_rng(12); n = 512; g = np.ones((n, n, 3)) * rgb("#cfc5b2") * (1 + 0.04 * noise(r, n, 40, "wrap") + 0.02 * noise(r, n, 1.5, "wrap"))[..., None]
    for s, dens, c in ((1.0, 0.0016, "#6d4f38"), (1.9, 0.0004, "#7a5b42")): d = nd.gaussian_filter((r.random((n, n)) < dens).astype(float), s, mode="wrap"); g = mix(g, rgb(c), np.clip(d / d.max() * 2.2, 0, 1) * 0.8)
    save("stoneware-light", {"color": "#ffffff", "size_m": [0.12, 0.12], "normal_strength": 0.6}, g, normal(noise(r, n, 5, "wrap"), 0.05), 0.42 + 0.05 * noise(r, n, 20, "wrap"))
    g = np.ones((n, n, 3)) * rgb("#7f877a") * (1 + 0.05 * noise(r, n, 45, "wrap") + 0.035 * noise(r, n, 1.2, "wrap"))[..., None]; save("ceramic-matte-sage", {"color": "#ffffff", "size_m": [0.12, 0.12], "normal_strength": 0.6}, g, normal(noise(r, n, 1.6, "wrap"), 0.05), 0.78 + 0.03 * noise(r, n, 20, "wrap"))
    a = noise(r, n, 18, "wrap"); b = noise(r, n, 2.0, "wrap"); g = mix(rgb("#4c6a78"), rgb("#7f9aa0"), 0.4 + 0.13 * a + 0.05 * b); save("glaze-blue-gray", {"color": "#ffffff", "size_m": [0.05, 0.05]}, g, None, 0.2 + 0.03 * a)


for f in (pothos, pilea, succulent, stem, soil, pottery): f()
