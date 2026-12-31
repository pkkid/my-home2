"""A second sheet of small prints for standing frames: two CC0 landscapes from media/tv-slides and a pressed fern, drawn here.

    uv run -q --with pillow --with numpy materials/print-small-landscapes-2/make.py
"""
import json, math, pathlib, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parents[1]
# id -> (slide, center of the crop, share of the picture's height, width and height in meters, left and top in the sheet)
PRINTS = {"cliff": ("04", 0.22, 0.96, 0.150, 0.190, 0.005, 0.005), "mist": ("09", 0.62, 0.92, 0.170, 0.120, 0.165, 0.005), "fern": (None, 0, 0, 0.130, 0.180, 0.345, 0.005)}
SHEET = (0.48, 0.20); K = 2560


def fern(w, h):
    """One frond on warm paper: a bent stem, pairs of leaflets that get shorter toward the tip, each with small teeth."""
    s = 3; W, H = w * s, h * s; im = Image.new("RGB", (W, H), "#ece5d3"); d = ImageDraw.Draw(im); rnd = random.Random(7); n = 30
    stem = lambda t: (W * (0.47 + 0.10 * math.sin(t * 1.9) - 0.02), H * (0.93 - 0.84 * t)); L = lambda t: W * 0.36 * min(1, (t + 0.02) * 5.5) ** 0.7 * (1 - t) ** 0.75 + W * 0.012
    for i in range(3, n):
        t = i / n; x, y = stem(t); u = stem(t + 0.01); a = math.atan2(u[1] - y, u[0] - x)
        for side in (-1, 1):
            b = a + side * math.radians(74 - 30 * t + rnd.uniform(-3, 3)); l = L(t) * rnd.uniform(0.94, 1.05); m = max(5, int(l / (W * 0.017))); g = rnd.uniform(-10, 10); c = tuple(int(q + g) for q in (72, 98, 58))
            for j in range(m):
                q = (j + 0.6) / m; px, py = x + math.cos(b - side * 0.25 * q) * l * q, y + math.sin(b - side * 0.25 * q) * l * q; r = W * 0.021 * (1 - q) ** 0.6 * (0.5 + 0.5 * (1 - t)) + W * 0.003
                for k in (-1, 1): e = b - k * 1.0; tip = (px + math.cos(e) * r * 1.35, py + math.sin(e) * r * 1.35); o = (math.cos(b) * r * 0.42, math.sin(b) * r * 0.42); d.polygon([(px - o[0], py - o[1]), ((px + tip[0]) / 2 - o[0], (py + tip[1]) / 2 - o[1]), tip, ((px + tip[0]) / 2 + o[0], (py + tip[1]) / 2 + o[1]), (px + o[0], py + o[1])], fill=c)
            d.line([(x, y), (x + math.cos(b - side * 0.2) * l, y + math.sin(b - side * 0.2) * l)], fill=(58, 76, 44), width=max(1, round(W * 0.0028)))
    d.line([stem(k / 60) for k in range(-3, 60)], fill=(84, 78, 46), width=round(W * 0.008), joint="curve"); im = im.resize((w, h), Image.LANCZOS); a = np.asarray(im, float); g = np.random.default_rng(3)
    grain = np.asarray(Image.fromarray((g.random((h, w)) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2)), float) / 255 - 0.5; return Image.fromarray(np.clip(a * (1 + grain[..., None] * 0.16), 0, 255).astype(np.uint8))


W, H = SHEET; out = Image.new("RGB", (round(W * K), round(H * K)), "#d8d6cf"); g = 0.003
for s, cx, part, w, h, x, y in PRINTS.values():
    size = (round((w + 2 * g) * K), round((h + 2 * g) * K))
    if s is None: tile = fern(*size)
    else: im = Image.open(ROOT / f"media/tv-slides/landscape-{s}.jpg").convert("RGB"); ch = im.height * part; cw = ch * w / h; l = min(max(cx * im.width - cw / 2, 0), im.width - cw); t = (im.height - ch) / 2; tile = im.resize(size, Image.LANCZOS, box=(l, t, l + cw, t + ch))
    out.paste(tile, (round((x - g) * K), round((y - g) * K)))
a = 16 + np.asarray(out, float) * 0.86; Image.fromarray(a.astype(np.uint8)).save(HERE / "color.jpg", quality=92)
(HERE / "material.json").write_text(json.dumps({"id": HERE.name, "source": "make.py: two crops from media/tv-slides (Poly Haven panoramas white_cliff_top and cape_hill) and a fern drawn by code", "license": "CC0-1.0", "size_m": list(SHEET), "roughness": 0.35, "files": {"color": "color.jpg"}}, indent=2) + "\n")
