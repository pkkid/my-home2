#!/usr/bin/env python3
"""Makes the food in the pantry's jars and bags, and the skins of onions and potatoes:  uv run -q --with numpy --with pillow assets/closet-kit/grains.py [id ...]
Every grain is a small solid that lies on the ones below it. The pictures repeat without a seam. All original work."""
import json, sys
import numpy as np
from cloths import ROOT, hexa, save, soft


def heap(mid, about, size, n, length, width, colors, kind="grain", count=None, flat=1.0, spread=np.pi, shade=0.62, rough=0.6, depth=1.0, tone=0.07, **more):
    """length, width in meters. kind: grain, bean, flake, tube, or lentil."""
    r = np.random.default_rng(len(mid) * 77 + n); px = n / size; a, b = length * px / 2, width * px / 2; count = count or int(9 * n * n / (4 * a * b)); Z = np.full((n, n), -9e9); C = np.zeros((n, n, 3)) + hexa(colors[0]) * 0.25; m = int(max(a, b) * 1.15) + 2; gy, gx = np.mgrid[-m:m + 1, -m:m + 1]
    for k in range(count):
        t = r.uniform(-spread, spread) / (1 if spread == np.pi else 2); ka, kb = a * r.uniform(0.86, 1.1), b * r.uniform(0.88, 1.1); x0, y0 = r.integers(0, n, 2); u = (gx * np.cos(t) + gy * np.sin(t)) / ka; v = (-gx * np.sin(t) + gy * np.cos(t)) / kb; c = hexa(colors[r.integers(len(colors))]) * (1 + r.normal() * tone); tilt = r.uniform(-0.25, 0.25) * kb; base = (k / count) * b * 4.5
        if kind == "bean": v = v + 0.30 * (u * u - 0.35); q = 1 - np.abs(u) ** 2.3 - v * v; ins = q > 0; h = np.sqrt(np.clip(q, 0, 1)); col = np.ones((*u.shape, 3)) * c * (1 + 0.10 * h[..., None]); eye = (u * 4.4) ** 2 + ((v + 0.66) * 6) ** 2 < 1; col[eye & (k % 3 == 0)] = hexa("#d8c0a8") * 0.8
        elif kind == "tube":
            cut = 0.42; e = u + cut * (kb / ka) * 1.1 * v; ins = (np.abs(e) < 0.92) & (np.abs(v) < 1); h = np.sqrt(np.clip(1 - v * v, 0, 1)); col = np.ones((*u.shape, 3)) * c * (1 - 0.10 * (0.5 + 0.5 * np.cos(np.arcsin(np.clip(v, -1, 1)) * 22))[..., None]); mouth = ins & (e > 0.92 - 0.55 * kb / ka * 1.35 * h) ; ring = mouth & (h > 0.60) & (e < 0.92 - 0.10 * kb / ka); col[mouth] = c * 1.04; col[ring] = c * 0.42; h = np.where(ring, h * 0.5, h)
        elif kind == "flake": w = 1 + 0.10 * np.sin(5 * np.arctan2(v, u) + k); q = 1 - (u * u + v * v) * w; ins = q > 0; h = np.clip(q * 5, 0, 1) * (0.72 + 0.2 * np.sin(u * 3 + k)); col = np.ones((*u.shape, 3)) * c * (0.88 + 0.12 * np.clip(q * 3, 0, 1))[..., None]; col[(np.abs(v) < 0.05) & (np.abs(u) < 0.7)] *= 0.84
        else: q = 1 - np.abs(u) ** (2.6 if kind == "grain" else 2) - v * v; ins = q > 0; h = np.sqrt(np.clip(q, 0, 1)); col = np.ones((*u.shape, 3)) * c * (0.90 + 0.10 * h)[..., None]
        zz = base + h * kb * flat + u * tilt; yy, xx = (y0 + gy) % n, (x0 + gx) % n; win = ins & (zz > Z[yy, xx]); Z[yy[win], xx[win]] = zz[win]; C[yy[win], xx[win]] = col[win]
    Z = np.maximum(Z, np.percentile(Z, 1.5) if (Z > -9e8).all() else Z[Z > -9e8].min()); f = np.fft.fft2(Z); q = np.hypot(*np.meshgrid(np.fft.fftfreq(n), np.fft.fftfreq(n))); wide = np.real(np.fft.ifft2(f * np.exp(-2 * (np.pi * q * b * 0.9) ** 2))); ao = np.clip(1 + (Z - wide) / (b * 1.6), shade * 0.55, 1.08)      # what lies deep between others is darker
    save(mid, about, C * (0.35 + 0.65 * ao[..., None]), np.real(np.fft.ifft2(f * np.exp(-2 * (np.pi * q * 0.7) ** 2))), depth, size, rough, **more)


def spaghetti(mid):
    n = 512; r = np.random.default_rng(5); N = 52; x = np.arange(n); H = np.full((n, n), -9.0); C = np.zeros((n, n, 3)); y = np.arange(n)[:, None] / n
    for k in range(N * 2):
        c = (k + 0.5) / (N * 2) * n + 2.4 * np.sin(2 * np.pi * (y + r.random())) * r.uniform(0, 1); w = n / N * 0.46; d = (x - c + n / 2) % n - n / 2; h = np.sqrt(np.clip(1 - (d / w) ** 2, 0, 1)); z = np.where(np.abs(d) < w, h * w + (k % 2) * w * r.uniform(0.6, 1.0), -9); win = z > H; H = np.where(win, z, H); C[win] = (hexa("#ebcb80") * (1 + r.normal() * 0.05) * (0.42 + 0.58 * h[..., None]))[win]
    save(mid, "Spaghetti lying side by side, seen through its bag. Runs along v", C, H, 0.8, 0.09, 0.26)


def onion(mid):
    n = 512; r = np.random.default_rng(3); x = np.arange(n)[None, :] / n; y = np.arange(n)[:, None] / n; line = sum(np.cos(2 * np.pi * (k * x + r.random()) + 0.6 * np.sin(2 * np.pi * (y + r.random()))) * a for k, a in ((11, 0.5), (23, 0.6), (37, 0.45), (64, 0.3))); vein = np.clip(line - 0.9, 0, 1); c = hexa("#b27e45") * (1 + 0.16 * soft(n, 4, 7)[..., None]) * (1 + 0.05 * line[..., None]); c = c * (1 - 0.30 * vein[..., None]) + hexa("#e6b878") * 0.10 * np.clip(soft(n, 7, 9), 0, 1)[..., None]
    save(mid, "Papery skin of a yellow onion. Veins run along v", c, vein * 2 + soft(n, 30, 2), 0.8, 0.10, 0.36)


def potato(mid):
    n = 512; r = np.random.default_rng(8); s = soft(n, 60, 5); c = hexa("#b88d58") * (1 + 0.10 * soft(n, 5, 4)[..., None] + 0.10 * s[..., None] + 0.05 * soft(n, 160, 6)[..., None]); h = s * 1.2 + soft(n, 140, 11) * 0.8; g = np.arange(n)
    for _ in range(90): x0, y0, q = r.integers(0, n), r.integers(0, n), r.uniform(1.0, 2.6); d = ((g[None] - x0 + n / 2) % n - n / 2) ** 2 + ((g[:, None] - y0 + n / 2) % n - n / 2) ** 2; e = np.exp(-d / (2 * q * q)); c = c * (1 - 0.38 * e[..., None]); h = h - e * 1.4
    save(mid, "Clean potato skin with small pores", c, h, 1.0, 0.10, 0.74)


ALL = {
    "food-rice": lambda m: heap(m, "White long grain rice", 0.05, 640, 0.0066, 0.0021, ["#ece6d6", "#f3eee2", "#e4dcc8"], rough=0.5),
    "food-beans-red": lambda m: heap(m, "Dried red kidney beans", 0.09, 640, 0.0165, 0.0085, ["#6a2420", "#7a2c25", "#5a1d1c"], "bean", rough=0.28, tone=0.10),
    "food-oats": lambda m: heap(m, "Rolled oats", 0.07, 640, 0.0095, 0.0068, ["#dcc7a0", "#e6d5b2", "#cfb78c", "#ead9ba"], "flake", flat=0.35, rough=0.85, shade=0.8),
    "food-lentils": lambda m: heap(m, "Dried green and brown lentils", 0.06, 640, 0.0058, 0.0056, ["#8d7f48", "#7a6a3b", "#9a8a55", "#6e5a34"], "lentil", flat=0.5, rough=0.5),
    "food-penne": lambda m: heap(m, "Penne seen through a clear bag", 0.16, 1024, 0.044, 0.0098, ["#e3b663", "#dfae58", "#e9c074"], "tube", count=620, rough=0.24, depth=0.8, tone=0.04),
    "food-spaghetti": spaghetti, "skin-onion": onion, "skin-potato": potato,
}
if __name__ == "__main__":
    for k in sys.argv[1:] or ALL: ALL[k](k)
