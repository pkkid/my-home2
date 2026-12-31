"""Banana skin, basket cane, and wine bottle glass, foil, and labels for the dining room. All drawn by code, all made up.

    uv run -q --with pillow --with numpy --with scipy materials/banana-skin/make.py
"""
import json, math, pathlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as nd
HERE = pathlib.Path(__file__).resolve().parents[1]; FONT = HERE.parent / ".tools/blender"
to = lambda c: np.where(c <= 0.04045, c / 12.92, ((np.maximum(c, 0) + 0.055) / 1.055) ** 2.4); back = lambda c: np.where(c <= 0.0031308, c * 12.92, 1.055 * np.clip(c, 0.0031308, None) ** (1 / 2.4) - 0.055)
rgb = lambda h: to(np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])); mix = lambda a, b, t: a + (b - a) * np.clip(t, 0, 1)[..., None]
def noise(r, shape, s, mode="wrap"): a = nd.gaussian_filter(r.normal(size=shape), s, mode=mode); return a / a.std()
def normal(h, k): gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2 * k; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2 * k; n = np.stack([-gx, gy, np.ones_like(h)], -1); return n / np.linalg.norm(n, axis=2, keepdims=True) * 0.5 + 0.5
jpg = lambda a, p, q=93: Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(p, quality=q)


def save(mid, spec, color=None, nrm=None, rough=None):
    out = HERE / mid; out.mkdir(exist_ok=True); files = {}
    if color is not None: jpg(back(color), out / "color.jpg"); files["color"] = "color.jpg"
    if nrm is not None: jpg(nrm, out / "normal.jpg", 92); files["normal"] = "normal.jpg"
    if rough is not None: jpg(rough, out / "roughness.jpg", 90); files["roughness"] = "roughness.jpg"
    (out / "material.json").write_text(json.dumps({"id": mid, "source": "drawn by materials/banana-skin/make.py", "license": "made for this project", **spec, "files": files}, indent=2) + "\n"); print(mid)


def banana():                                                  # u: stem (0) to tip (1), v: around. Four different bananas stacked in v
    W, H = 1024, 1024; r = np.random.default_rng(5); u = np.linspace(0, 1, W)[None].repeat(H, 0); c = np.ones((H, W, 3)) * rgb("#e6b93c")
    c = mix(c, rgb("#efcb5e"), 0.45 + 0.22 * noise(r, (H, W), (18, 60))); c = mix(c, rgb("#d5a236"), 0.10 * noise(r, (H, W), (3, 40)))
    c = mix(c, rgb("#a9a83e"), np.clip(1 - u / (0.17 + 0.03 * noise(r, (H, W), (30, 30))), 0, 1) ** 0.8 * 0.85); c = mix(c, rgb("#b9ae45"), np.clip((u - 0.90) / 0.06, 0, 1) * 0.5)
    freck = np.zeros((H, W))
    for _ in range(420):
        x, y = r.uniform(0.18, 0.93) * W, r.uniform(0, H); a, b = r.uniform(1, 5) * (3 if r.random() < 0.06 else 1), r.uniform(0.8, 2.2); x0, x1, y0, y1 = int(max(0, x - 30)), int(min(W, x + 30)), int(max(0, y - 14)), int(min(H, y + 14)); yy, xx = np.mgrid[y0:y1, x0:x1]
        freck[y0:y1, x0:x1] = np.maximum(freck[y0:y1, x0:x1], np.clip(1.6 - np.hypot((xx - x) / a, (yy - y) / b), 0, 1) * r.uniform(0.25, 0.8))
    c = mix(c, rgb("#7a5222"), freck * 0.75); c = mix(c, rgb("#5a3f1e"), np.clip((u - 0.965) / 0.012 + 0.2 * noise(r, (H, W), (8, 5)), 0, 1)); c = mix(c, rgb("#6d5a2a"), np.clip((0.018 - u) / 0.012 + 0.2 * noise(r, (H, W), (8, 5)), 0, 1))
    save("banana-skin", {"size_m": [0.20, 0.48], "roughness": 0.45, "roughness_range": [0.34, 0.6], "normal_strength": 0.4, "texels_per_m": 5000}, c, normal(noise(r, (H, W), (4, 26)), 0.12), 0.4 + 0.12 * noise(r, (H, W), 12) + 0.4 * freck)


def cane():
    N = 512; r = np.random.default_rng(8); f = noise(r, (N, N), (1.2, 60)); g = noise(r, (N, N), (9, 40)); t = noise(r, (N, N), (30, 30)); c = mix(np.ones((N, N, 3)) * rgb("#b28743"), rgb("#7f5524"), 0.30 + 0.16 * f + 0.20 * g); c = mix(c, rgb("#d3ad68"), 0.12 * t)
    save("rattan-gold", {"size_m": [0.12, 0.03], "roughness_range": [0.26, 0.5], "normal_strength": 0.5, "texels_per_m": 4000}, c, normal(f, 0.25), 0.45 + 0.16 * g)


def label(mid, paper, ink, accent, lines):
    W, H = 1024, 1152; f = next(pathlib.Path(__file__).parents[2].glob(".tools/blender/*/datafiles/fonts/Inter.woff2")); r = np.random.default_rng(len(mid)); s = 2; im = Image.new("RGB", (W * s, H * s), paper); d = ImageDraw.Draw(im); m = 56 * s
    d.rectangle([m, m, W * s - m, H * s - m], outline=accent, width=5 * s); d.rectangle([m + 14 * s, m + 14 * s, W * s - m - 14 * s, H * s - m - 14 * s], outline=accent, width=2 * s)
    cx, cy = W * s / 2, 400 * s                                 # a sprig with grapes
    for k in range(5):
        for j in range(5 - k): x = cx + (j - (4 - k) / 2) * 62 * s; y = cy + k * 54 * s; q = 28 * s; d.ellipse([x - q, y - q, x + q, y + q], outline=ink, width=5 * s)
    d.line([(cx, cy - 34 * s), (cx + 14 * s, cy - 110 * s)], fill=ink, width=8 * s)
    for sx in (-1, 1): leaf = [(cx + 14 * s + sx * (12 + 150 * math.sin(math.pi * t / 2)) * s * 1.0, cy - (92 + 60 * math.sin(math.pi * t) * w) * s) for w in (1, -0.35) for t in (np.linspace(0, 1, 24) if w == 1 else np.linspace(1, 0, 24))]; d.polygon(leaf, outline=ink, width=5 * s)
    for t, y, size, col, sp in lines:
        ft = ImageFont.truetype(str(f), size * s); w = sum(d.textlength(ch, font=ft) + sp * s for ch in t) - sp * s; x = cx - w / 2
        for ch in t: d.text((x, y * s), ch, font=ft, fill=col, anchor="ls"); x += d.textlength(ch, font=ft) + sp * s
    d.line([(cx - 190 * s, 905 * s), (cx + 190 * s, 905 * s)], fill=accent, width=3 * s); a = to(np.asarray(im.resize((W, H), Image.LANCZOS), float) / 255); fib = noise(r, (H, W), (1.0, 3)); a *= (1 + 0.012 * fib + 0.012 * noise(r, (H, W), 40))[..., None]
    save(mid, {"size_m": [0.080, 0.090], "roughness": 0.72, "normal_strength": 0.3, "texels_per_m": 12800}, a, normal(fib, 0.08))


banana(); cane(); label("label-wine-red", "#ddd3bd", "#4a1a1e", "#9a7b45", [("RED WINE", 830, 104, "#4a1a1e", 16), ("DRY TABLE WINE", 1000, 46, "#4a3a30", 14)]); label("label-wine-white", "#e0dccc", "#46573a", "#a8935a", [("WHITE WINE", 830, 92, "#46573a", 12), ("DRY TABLE WINE", 1000, 46, "#4a4a3a", 14)])
for mid, c, rough, metal in (("glass-bottle-green", "#0c1710", 0.05, 0), ("glass-bottle-olive", "#4e521f", 0.05, 0), ("foil-burgundy", "#4d1219", 0.34, 0.45), ("foil-gold", "#a98c50", 0.32, 0.8)): save(mid, {"color": c, "roughness": rough, "metallic": metal})
