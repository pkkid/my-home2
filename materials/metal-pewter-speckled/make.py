"""Draws the two finishes of the wide pewter picture frame (speckled edge and brushed flat) and the painted wood of the three
hanging cutting boards: metal-pewter-speckled, metal-pewter-brushed, wood-board-brown, paint-board-slate, paint-board-white, leather-band-tan.
Run: uv run --with numpy --with scipy --with pillow materials/metal-pewter-speckled/make.py"""
import json, pathlib
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as blur

ROOT = pathlib.Path(__file__).resolve().parents[1]; N = 1024
rgb = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float) / 255


def field(seed, *sigma): a = blur(np.random.default_rng(seed).normal(size=(N, N)), sigma, mode="wrap"); return a / a.std()


def save(mid, color, height, rough, size, metal, strength, note):
    d = ROOT / mid; d.mkdir(exist_ok=True); px = N / size; gy, gx = (np.roll(height, -1, k) - np.roll(height, 1, k) for k in (0, 1)); n = np.stack([-gx * px / 2, gy * px / 2, np.ones_like(gx)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    for k, a in (("color", np.clip(color, 0.015, 0.93)), ("normal", n * 0.5 + 0.5), ("roughness", np.clip(rough, 0.05, 1))): Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(d / f"{k}.jpg", quality=93)
    r = np.clip(rough, 0.05, 1); (d / "material.json").write_text(json.dumps({"id": mid, "source": "drawn by materials/metal-pewter-speckled/make.py" + note, "license": "made for this project", "color": "#ffffff", "metallic": metal, "roughness_range": [round(float(np.percentile(r, 2)), 2), round(float(np.percentile(r, 98)), 2)], "normal_strength": strength, "size_m": [size, size], "texels_per_m": round(N / size), "files": {"color": "color.jpg", "normal": "normal.jpg", "roughness": "roughness.jpg"}}, indent=2) + "\n")


def pewter():
    big, mid, fine = field(1, 30, 30), field(2, 5, 5), field(3, 1.3, 1.3); pits = np.clip((field(4, 1.7, 1.7) - 1.45) / 0.6, 0, 1) * np.clip(field(5, 14, 14) + 1.1, 0, 1); small = np.clip((field(6, 1.2, 1.2) - 1.7) / 0.5, 0, 1); hole = (np.maximum(pits, small * 0.7) * 0.8)[..., None]
    c = rgb("#85807a") * (1 + 0.05 * big + 0.05 * mid + 0.05 * fine)[..., None]; c = c * (1 - hole) + rgb("#2c2927") * hole; save("metal-pewter-speckled", c, 0.00006 * blur(mid, 1) - 0.00022 * blur(hole[..., 0], 0.8), 0.42 + 0.05 * mid + 0.3 * hole[..., 0], 0.2, 0.45, 1.0, "")
    line, long, cross = field(11, 0.6, 22), field(12, 1.3, 70), field(13, 40, 40); fleck = np.clip((field(14, 1.4, 4.0) - 2.6) / 0.5, 0, 1)[..., None]; c = rgb("#7d776f") * (1 + 0.045 * line + 0.028 * long + 0.035 * cross)[..., None]; c = c * (1 - fleck) + rgb("#2f2b28") * fleck; save("metal-pewter-brushed", c, 0.000012 * line + 0.00002 * long - 0.0001 * blur(fleck[..., 0], 0.8), 0.40 + 0.05 * line + 0.04 * cross + 0.25 * fleck[..., 0], 0.2, 0.45, 1.0, "")


def boards():
    for k, (mid, hexa, grain, rough) in enumerate((("wood-board-brown", "#75635a", 0.045, 0.62), ("paint-board-slate", "#494c55", 0.014, 0.6), ("paint-board-white", "#dcd9d3", 0.012, 0.55))):      # grain runs upright
        warp = 14 * field(20 + k, 90, 24); y, x = np.mgrid[:N, :N]; pores = field(30 + k, 22, 0.8); rings = np.sin((x + warp) / N * 2 * np.pi * 26 + 1.4 * field(40 + k, 120, 40)); wide = field(50 + k, 200, 16); g = 0.45 * pores + 0.45 * rings + 0.5 * wide
        c = rgb(hexa) * (1 + grain * g)[..., None]; save(mid, c, 0.000022 * pores + 0.000016 * rings, rough + 0.05 * pores * 0.6, 0.3, 0, 0.8, "")
    a, b = field(60, 7, 7), field(61, 1.6, 1.6); save("leather-band-tan", rgb("#93785f") * (1 + 0.035 * a + 0.02 * b)[..., None], 0.00002 * b, 0.62 + 0.04 * b, 0.12, 0, 0.8, "")


pewter(); boards()
