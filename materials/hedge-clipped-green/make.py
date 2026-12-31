#!/usr/bin/env -S uv run --quiet --python 3.12 --with numpy --with opencv-python-headless python
"""The dense outside of a clipped hedge: some thousand small leaves in layers, dark between them. Repeats without a seam."""
import json, pathlib
import cv2, numpy as np
HERE = pathlib.Path(__file__).resolve().parent; N, M, K = 1024, 0.64, 2; rnd = np.random.default_rng(4); S = N * K
col = np.zeros((S, S, 3), np.float32) + np.array([0.012, 0.020, 0.008], np.float32); hei = np.zeros((S, S), np.float32)
total = 9500
for i in range(total):
    d = i / total; x, y = rnd.uniform(0, S, 2); a = rnd.uniform(0, 2 * np.pi); l = rnd.uniform(0.017, 0.027) / M * S; w = l * rnd.uniform(0.46, 0.60); tilt = rnd.uniform(0.6, 1.0); w *= tilt
    r = int(l) + 2; g = np.mgrid[-r:r + 1, -r:r + 1].astype(np.float32); u = g[1] * np.cos(a) + g[0] * np.sin(a); v = -g[1] * np.sin(a) + g[0] * np.cos(a); t = u / (l / 2); half = w / 2 * np.clip(1 - np.abs(t) ** 2.2, 0, 1) ** 0.6; m = np.clip(half - np.abs(v) + 0.5, 0, 1) * (np.abs(t) < 1)
    young = rnd.random() < 0.16 * d; base = np.array([0.115, 0.190, 0.042] if young else [0.050, 0.098, 0.026], np.float32) * rnd.uniform(0.75, 1.25) * (0.30 + 0.70 * d ** 1.3); rib = 1 + 0.28 * np.exp(-(v / (w * 0.05 + 0.7)) ** 2); shade = 1 + 0.12 * np.sign(v) * np.clip(np.abs(v) / (w * 0.1), 0, 1)
    iy, ix = (np.arange(-r, r + 1) + int(y)) % S, (np.arange(-r, r + 1) + int(x)) % S; at = np.ix_(iy, ix); lean = rnd.normal(0, 0.0028, 2); h = 0.012 * d + (lean[0] * t + lean[1] * v / (w / 2 + 1)) + 0.0012 * np.abs(v) / (w / 2 + 1)
    col[at] = col[at] * (1 - m[..., None]) + base * (rib * shade)[..., None] * m[..., None]; hei[at] = np.where(m > 0.5, h, hei[at])
soft = lambda a, k: cv2.blur(np.tile(a, (3, 3)), (k, k))[S:2 * S, S:2 * S]
occ = np.clip(1 - (soft(hei, 31) - hei) * 70, 0.45, 1.08); col *= occ[..., None]; small = lambda a: cv2.resize(a, (N, N), interpolation=cv2.INTER_AREA)
col, h = small(col), small(np.clip(hei, 0, None)); srgb = np.where(col <= 0.0031308, col * 12.92, 1.055 * np.clip(col, 1e-6, 1) ** (1 / 2.4) - 0.055); px = M / N
gx, gy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * px), (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * px); lim = lambda g: np.tanh(g / 0.9) * 0.9; n = np.dstack([-lim(gx), lim(gy), np.ones_like(gx)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
save = lambda name, a, q=90: cv2.imwrite(str(HERE / name), np.clip(a * 255 + 0.5, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, q])
save("color.jpg", srgb[..., ::-1]); save("normal.jpg", (n * 0.5 + 0.5)[..., ::-1], 93); save("roughness.jpg", 0.86 - 0.22 * np.clip(h / 0.012, 0, 1))
print("mean", "#%02x%02x%02x" % tuple(int(c * 255) for c in srgb.mean((0, 1))))
(HERE / "material.json").write_text(json.dumps({"id": "hedge-clipped-green", "note": "The dense outside of a clipped hedge, leaves of about 2 cm. Made by materials/hedge-clipped-green/make.py", "source": "made for this project", "license": "Original work", "size_m": [M, M], "texels_per_m": round(N / M), "files": {"color": "color.jpg", "normal": "normal.jpg", "roughness": "roughness.jpg"}}, indent=2) + "\n")
