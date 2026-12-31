"""The printed top of the doormat: whitewashed gray planks with nail heads, WELCOME between two lines, scrolls in an oval. Drawn by code.

    uv run -q --with pillow --with numpy --with scipy materials/mat-welcome-gray/make.py        (needs the free font Libertinus Serif)
"""
import json, math, pathlib, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as nd
OUT = pathlib.Path(__file__).resolve().parent; W, H = 2048, 1132; S = 2; PX = W / 0.76
to = lambda c: np.where(c <= 0.04045, c / 12.92, ((np.maximum(c, 0) + 0.055) / 1.055) ** 2.4); back = lambda c: np.where(c <= 0.0031308, c * 12.92, 1.055 * np.clip(c, 0.0031308, None) ** (1 / 2.4) - 0.055)
rgb = lambda h: to(np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])); mix = lambda a, b, t: a + (b - a) * np.clip(t, 0, 1)[..., None]
def noise(r, s, shape=(H, W)): a = nd.gaussian_filter(r.normal(size=shape), s, mode="wrap"); return a / a.std()
r = np.random.default_rng(6); ROWS = 5; h = H / ROWS; y, x = np.mgrid[0:H, 0:W].astype(float); k = np.clip((y / h).astype(int), 0, ROWS - 1); c = np.zeros((H, W, 3))
for i in range(ROWS):
    m = k == i; hair, broad = noise(r, (1.3, 90)), noise(r, (7, 200)); warp = nd.gaussian_filter(r.normal(size=(H, W)), (60, 160)); warp = warp / warp.std() * 9; rings = np.sin((y + warp + 5 * broad) / (3.4 + i * 0.5)); g = 0.50 + 0.13 * hair + 0.13 * broad + 0.07 * rings + r.uniform(-0.12, 0.12)
    p = mix(mix(np.ones((H, W, 3)) * rgb("#8d867f"), rgb("#d3cdc6"), g), rgb("#6d655e"), np.clip(hair - 1.5, 0, 1) * 0.55); c[m] = p[m]
edge = np.minimum(y - k * h, (k + 1) * h - y); wav = 1.6 + 0.7 * noise(r, (3, 40)); inner = (y > 6) & (y < H - 6); c = mix(c, rgb("#2c2724"), np.clip(wav - edge, 0, 1) * inner * 0.9); c = mix(c, rgb("#5a524b"), np.clip(1 - edge / 9, 0, 1) * inner * 0.35)
for i in range(ROWS):
    for px in (60, W - 60):
        for f in (0.24, 0.76): d = np.hypot(x - px - r.uniform(-8, 8), y - (i + f) * h - r.uniform(-4, 4)); c = mix(c, rgb("#26211e"), np.clip(5.2 - d, 0, 1) * 0.9); c = mix(c, rgb("#5d4c40"), np.clip(1 - d / 14, 0, 1) * 0.3)
ink = Image.new("L", (W * S, H * S), 0); d = ImageDraw.Draw(ink); font = lambda size: ImageFont.truetype(subprocess.run(["fc-match", "-f", "%{file}", "Libertinus Serif:bold"], capture_output=True, text=True).stdout, size * S)
cx, cy = W / 2, H / 2; L = lambda pts, w: d.line([(a * S, b * S) for a, b in pts], fill=255, width=int(w * S), joint="curve")
bh, bw = 118, 800
for t, w in ((0, 9), (16, 4)): L([(cx - bw - t, cy - bh - t), (cx + bw + t, cy - bh - t), (cx + bw + t, cy + bh + t), (cx - bw - t, cy + bh + t), (cx - bw - t, cy - bh - t - w / 2)], w)
def spaced(text, size, y0, gap, xc=cx, squash=1.0):
    f = font(size); w = [d.textlength(q, font=f) / S for q in text]; X = xc - (sum(w) + gap * (len(text) - 1)) / 2
    for q, a in zip(text, w): d.text((X * S, y0 * S), q, font=f, fill=255, anchor="ls"); X += a + gap
spaced("WELCOME", 218, cy + 72, 56)
RX, RY = 760, 356                                              # the oval shows above and below the band
for s in (-1, 1):
    a0 = math.asin((bh + 16) / RY); L([(cx + RX * math.cos(a), cy + s * RY * math.sin(a)) for a in np.linspace(a0, math.pi - a0, 140)], 7); L([(cx + (RX - 26) * math.cos(a), cy + s * (RY - 18) * math.sin(a)) for a in np.linspace(a0 + 0.02, math.pi - a0 - 0.02, 140)], 3)
    def curl(x0, y0, R, turns, start, hand, w): L([(x0 + R * (1 - 0.86 * t) * math.cos(start + hand * turns * 2 * math.pi * t), y0 + s * R * (1 - 0.86 * t) * math.sin(start + hand * turns * 2 * math.pi * t)) for t in np.linspace(0, 1, 60)], w)
    for q in (-1, 1):
        for xo, R, w in ((92, 40, 6), (208, 52, 7), (338, 44, 6), (446, 30, 5)): curl(cx + q * xo, cy + s * (206 + (R - 40) * 0.2), R, 1.35, math.pi * (0.5 if q > 0 else 0.5), q, w)
        L([(cx + q * t, cy + s * (212 + 52 * math.sin(t / 128 * math.pi) * (1 - t / 620) - t * 0.10)) for t in np.linspace(20, 560, 120)], 6)
        for t in (150, 275, 395, 500): X, Y = cx + q * t, cy + s * (262 - t * 0.17); d.ellipse([(X - 8) * S, (Y - 8) * S, (X + 8) * S, (Y + 8) * S], fill=255)
    Y = cy + s * 236; d.polygon([((cx + a) * S, (Y + b) * S) for a, b in ((0, -34), (17, 0), (0, 34), (-17, 0))], fill=255)
spaced("FAMILY &", 76, cy - RY - 24 + 0, 86); spaced("FRIENDS", 76, cy + RY + 24 + 52, 96)
a = np.asarray(ink.resize((W, H), Image.LANCZOS), float) / 255; worn = np.clip(0.93 + 0.05 * noise(r, (1.2, 8)), 0, 1); c = mix(c, rgb("#23201f"), a * worn)
yy, xx = np.mgrid[0:H, 0:W]; pile = 0.5 + 0.5 * np.sin(xx * 2 * math.pi / 6) * np.sin(yy * 2 * math.pi / 6); c *= (0.90 + 0.12 * pile + 0.03 * noise(r, 0.7))[..., None]
gx = (np.roll(pile, -1, 1) - np.roll(pile, 1, 1)) / 2; gy = (np.roll(pile, -1, 0) - np.roll(pile, 1, 0)) / 2; n = np.stack([-gx, gy, np.ones_like(gx)], -1); n = n / np.linalg.norm(n, axis=2, keepdims=True) * 0.5 + 0.5
jpg = lambda q, p, ql: Image.fromarray((np.clip(q, 0, 1) * 255 + 0.5).astype(np.uint8)).save(p, quality=ql); jpg(back(c), OUT / "color.jpg", 92); jpg(n, OUT / "normal.jpg", 88)
(OUT / "material.json").write_text(json.dumps({"id": "mat-welcome-gray", "source": "drawn by materials/mat-welcome-gray/make.py, lettering in Libertinus Serif (OFL)", "license": "made for this project", "size_m": [0.76, 0.42], "roughness": 0.92, "normal_strength": 0.6, "texels_per_m": 2690, "files": {"color": "color.jpg", "normal": "normal.jpg"}}, indent=2) + "\n")
