"""Everything inside a planted aquarium, drawn by code: river gravel, water plant leaves, small silver fish, driftwood, dark stones, and the glass edges.

    uv run -q --with pillow --with numpy --with scipy materials/gravel-river-tan/make.py"""
import json, math, pathlib
import numpy as np
from PIL import Image
from scipy import ndimage as nd
from scipy.spatial import cKDTree
HERE = pathlib.Path(__file__).resolve().parents[1]
to = lambda c: np.where(c <= 0.04045, c / 12.92, ((np.maximum(c, 0) + 0.055) / 1.055) ** 2.4); back = lambda c: np.where(c <= 0.0031308, c * 12.92, 1.055 * np.clip(c, 0.0031308, None) ** (1 / 2.4) - 0.055)
rgb = lambda h: to(np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]))
mix = lambda a, b, t: a + (b - a) * np.clip(t, 0, 1)[..., None]


def noise(r, shape, s, wrap="wrap"): a = nd.gaussian_filter(r.normal(size=shape), s, mode=wrap); return a / a.std()
def normal(h, k): gx, gy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2 * k, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2 * k; n = np.stack([-gx, gy, np.ones_like(h)], -1); return n / np.linalg.norm(n, axis=2, keepdims=True) * 0.5 + 0.5


def save(mid, spec, color=None, nrm=None, rough=None):
    out = HERE / mid; out.mkdir(exist_ok=True); files = {}; tone = rgb(spec["color"]) if "color" in spec else 1.0
    if color is not None: Image.fromarray((np.clip(back(color / tone), 0, 1) * 255 + 0.5).astype(np.uint8)).save(out / "color.jpg", quality=93); files["color"] = "color.jpg"
    if nrm is not None: Image.fromarray((nrm * 255 + 0.5).astype(np.uint8)).save(out / "normal.jpg", quality=92); files["normal"] = "normal.jpg"
    if rough is not None: Image.fromarray((np.clip(rough, 0, 1) * 255 + 0.5).astype(np.uint8)).save(out / "roughness.jpg", quality=90); files["roughness"] = "roughness.jpg"
    (out / "material.json").write_text(json.dumps({"id": mid, "source": "drawn by materials/gravel-river-tan/make.py", "license": "made for this project", **spec, **({"files": files} if files else {})}, indent=2) + "\n"); print(mid)


def gravel():                                                  # 0.2 m, pebbles of 2 to 6 mm in two layers
    r = np.random.default_rng(7); n = 1024; col = np.zeros((n, n, 3)); H = np.zeros((n, n)); y, x = np.mgrid[0:n, 0:n]; tones = [rgb(h) for h in ("#b48f63", "#c9a87c", "#96704a", "#d9c19a", "#7d5a3c", "#a98a68", "#8c7a66", "#c08d58", "#5f4a38", "#e0d0b4", "#a26b45", "#b9a78c")]
    for layer, count in ((0, 4200), (1, 2600)):
        p = r.random((count, 2)) * n; q = np.concatenate([p + (i * n, j * n) for i in (-1, 0, 1) for j in (-1, 0, 1)]); wx, wy = x + 2.5 * noise(r, (n, n), 6), y + 2.5 * noise(r, (n, n), 6); d, i = cKDTree(q).query(np.stack([wx, wy], -1).reshape(-1, 2), k=2); d1, d2, i = d[:, 0].reshape(n, n), d[:, 1].reshape(n, n), i[:, 0].reshape(n, n) % count
        gap = np.clip((d2 - d1) / 7.5, 0, 1); h = np.sqrt(gap * (2 - gap)); on = np.ones((n, n), bool) if layer == 0 else (r.random(count) < 0.55)[i] & (gap > 0.06); tone = np.array([tones[k] for k in r.choice(len(tones), count, p=[.15, .14, .12, .08, .10, .10, .07, .08, .05, .03, .05, .03])])[i] * r.uniform(0.75, 1.2, count)[i][..., None]
        speck = 1 + 0.10 * noise(r, (n, n), 1.2) + 0.08 * noise(r, (n, n), 3.5); c = tone * speck[..., None] * (0.42 + 0.58 * np.clip(gap * 2.2, 0, 1))[..., None]; lean = (r.normal(size=(count, 2)) * 0.18)[i]; h = h * 9 + layer * 5 + (lean[..., 0] * (wx - q[4 * count:5 * count][i][..., 0]) + lean[..., 1] * (wy - q[4 * count:5 * count][i][..., 1])) * 0.5
        col = np.where(on[..., None], c, col); H = np.where(on, h, H)
    save("gravel-river-tan", {"size_m": [0.2, 0.2], "texels_per_m": 5000, "normal_strength": 1.0}, col, normal(nd.gaussian_filter(H, 0.8, mode="wrap"), 0.55), 0.42 + 0.08 * noise(r, (n, n), 12) + 0.25 * (nd.gaussian_filter(H, 2, mode="wrap") < 2.5))


def leaves():                                                  # 6 leaves side by side, each 0.025 wide and 0.1 long, tips up
    w, h = 170, 1024; C, N, R = np.zeros((h, w * 6, 3)), np.zeros((h, w * 6, 3)), np.zeros((h, w * 6)); looks = [("#5d8f1f", "#86b534", "#b9d86a"), ("#4a7d22", "#6d9f30", "#a3c65c"), ("#7ba52c", "#a3c545", "#cfe488"), ("#33602a", "#4c7f38", "#86ac62"), ("#6d8f2a", "#93a63e", "#c2cc74"), ("#274d27", "#3a6632", "#6a8f55")]
    for k, (deep, light, rib) in enumerate(looks):
        r = np.random.default_rng(30 + k); y, x = np.mgrid[0:h, 0:w].astype(float); x = (x + 0.5) / w * 2 - 1; y = 1 - y / h; q = noise(r, (h, w), 22, "nearest"); ax = np.abs(x)
        along = sum(np.exp(-((ax - c * np.sin(np.pi * np.clip(y * 0.93 + 0.05, 0, 1)) ** 0.7) / 0.022) ** 2) for c in (0.34, 0.66, 0.88)); cross = np.clip((np.abs(((y * 30 - ax * 1.6 + 0.12 * q) % 1) - 0.5) * 2 - 0.80) / 0.2, 0, 1) * (1 - 0.4 * ax); mid = np.exp(-(x / 0.045) ** 2) * np.clip(1.25 - y, 0.25, 1)
        g = mix(rgb(deep), rgb(light), 0.5 + 0.26 * q + 0.15 * (y - 0.5)); g = mix(g, rgb(rib), 0.8 * mid + 0.34 * along + 0.16 * cross); g = mix(g, rgb("#8a7a35"), np.clip(noise(r, (h, w), 9, "nearest") - 2.35 + 0.5 * ax, 0, 1) * 0.55); g *= (1 + 0.05 * noise(r, (h, w), 1.6, "nearest"))[..., None]
        s = slice(k * w, k * w + w); C[:, s] = g; bump = -5 * mid - 1.8 * nd.gaussian_filter(along, 1.5) - 0.9 * nd.gaussian_filter(cross, 1.5) + 0.5 * q; N[:, s] = normal(bump, 0.28); R[:, s] = 0.36 + 0.04 * q
    save("leaf-aquatic", {"color": "#d3e08e", "size_m": [0.15, 0.1], "texels_per_m": 9000, "translucency": 0.34, "normal_strength": 0.8}, C, N, R)


def fish():                                                    # one side of a small silver fish: head on the left, belly at the bottom; the second row is a rosier one
    w, h = 768, 256; out = np.zeros((h * 2, w, 3)); rough = np.zeros((h * 2, w))
    for k in range(2):
        r = np.random.default_rng(50 + k); y, x = np.mgrid[0:h, 0:w].astype(float); x /= w; y = 1 - y / h
        g = mix(rgb("#b9beb6"), rgb(("#39423a", "#574a3e")[k]), np.clip((y - 0.60) * 3.0, 0, 1)); g = mix(g, rgb("#dcdacd"), np.clip((0.36 - y) * 3.5, 0, 1)); g = mix(g, rgb(("#9fb9b4", "#d9a08c")[k]), np.exp(-((y - 0.57) / 0.045) ** 2) * np.clip(x * 4 - 0.6, 0, 1) * 0.75); g = mix(g, rgb("#26302f"), np.exp(-((y - 0.50) / 0.022) ** 2) * np.clip(x * 5 - 2.6, 0, 1) * (0.75, 0.30)[k])
        a, b = x * 62, y * 26; row = np.floor(b); u = ((a + 0.5 * (row % 2)) % 1) - 0.5; v = (b % 1); sc = np.clip((np.hypot(u * 1.2, v - 0.2) - 0.46) / 0.14, 0, 1); body = np.clip((x - 0.22) * 12, 0, 1) * np.clip((0.86 - x) * 14, 0, 1); g = g * (1 - 0.42 * sc * body)[..., None]
        fin = np.clip((x - 0.82) * 30, 0, 1); rays = 0.5 + 0.5 * np.cos((y - 0.5) * 150 / (0.35 + x)); g = mix(g, rgb(("#a9a68f", "#c99a7c")[k]) * (0.55 + 0.45 * rays)[..., None], fin); gill = np.exp(-((np.hypot((x - 0.135) * 3, y - 0.52) - 0.21) / 0.013) ** 2) * (x > 0.13); g = g * (1 - 0.45 * gill)[..., None]
        e = np.hypot((x - 0.085) * 3.0, y - 0.60); g = mix(g, rgb("#d9d2a8"), (e < 0.075).astype(float)); g = mix(g, rgb("#0a0a0a"), (e < 0.048).astype(float)); g *= (1 + 0.04 * noise(r, (h, w), 3, "nearest"))[..., None]
        s = slice(k * h, k * h + h); out[s] = nd.gaussian_filter(g, (0.8, 0.8, 0)); rough[s] = 0.24 + 0.25 * fin + 0.05 * sc
    save("fish-silver", {"size_m": [0.045, 0.036], "texels_per_m": 14000, "metallic": 0.35}, out, None, rough)


def driftwood():
    r = np.random.default_rng(70); n = 512; warp = noise(r, (n, n), 40) * 14; y, x = np.mgrid[0:n, 0:n]; f = nd.gaussian_filter(r.normal(size=(n, n)), (1.6, 26), mode="wrap"); f /= f.std(); f = nd.map_coordinates(f, [(y + warp) % n, x], order=1, mode="wrap"); g = nd.gaussian_filter(r.normal(size=(n, n)), (5, 60), mode="wrap"); g /= g.std(); h = f + 1.4 * g
    c = mix(rgb("#1d130d"), rgb("#4a3324"), 0.42 + 0.20 * h); c = mix(c, rgb("#1f2a16"), np.clip(noise(r, (n, n), 18) - 0.7, 0, 1) * 0.55); save("driftwood-dark", {"size_m": [0.12, 0.12], "texels_per_m": 4000}, c, normal(h, 0.9), 0.62 + 0.05 * f)


def stone():
    r = np.random.default_rng(80); n = 512; a, b, c0 = noise(r, (n, n), 30), noise(r, (n, n), 5), noise(r, (n, n), 1.3); ridge = -np.abs(noise(r, (n, n), 14)); c = mix(rgb("#1c1e1f"), rgb("#4b4c4a"), 0.36 + 0.14 * a + 0.10 * b + 0.05 * c0); c = mix(c, rgb("#87857c"), np.clip(c0 * 0.5 + b * 0.5 - 1.55, 0, 1) * 0.5)
    save("stone-dark", {"size_m": [0.1, 0.1], "texels_per_m": 4000}, c, normal(3 * ridge + 1.2 * b + 0.35 * c0, 0.5), 0.52 + 0.05 * b)


gravel(); leaves(); fish(); driftwood(); stone()
save("glass-edge-aqua", {"color": "#a8cfc4", "roughness": 0.18, "translucency": 0.5})
save("backing-black", {"color": "#0c100f", "roughness": 0.35})
