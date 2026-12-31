"""Draws the two thermostat displays: 70 degrees on black glass, one pale blue with three dots above, one white.
uv run --with pillow --with numpy materials/display-thermostat-blue/make.py"""
import json, math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent; N, K = 512, 3


def stroke(d, pts, w, c):
    pts = [(x * N * K, y * N * K) for x, y in pts]; r = w * N * K / 2; d.line(pts, fill=c, width=round(2 * r), joint="curve")
    for x, y in pts: d.ellipse((x - r, y - r, x + r, y + r), fill=c)


def draw(mid, color, dots, high, w):
    glow = Image.new("L", (N * K, N * K), 0); d = ImageDraw.Draw(glow); wide, cy, gap = high * 0.56, 0.54, 0.085; x0 = 0.5 - gap / 2 - wide; top, low = cy - high / 2, cy + high / 2
    stroke(d, [(x0, top), (x0 + wide, top), (x0 + wide * 0.36, low)], w, 255); cx = 0.5 + gap / 2 + wide / 2; r = wide / 2; k = high / 2 - r
    stroke(d, [(cx + r * math.cos(a), cy + (k if math.sin(a) >= 0 else -k) + r * math.sin(a)) for a in (2 * math.pi * (i + 0.5) / 72 for i in range(73))], w, 255)
    if dots:
        for i in (-1, 0, 1): x = (0.5 + i * 0.075) * N * K; y = 0.17 * N * K; q = 0.013 * N * K; d.ellipse((x - q, y - q, x + q, y + q), fill=170)
    glow = glow.resize((N, N), Image.LANCZOS); halo = glow.filter(ImageFilter.GaussianBlur(7)).point(lambda v: v * 0.22); base = Image.new("RGB", (N, N), (5, 5, 6)); ink = Image.new("RGB", (N, N), color); base.paste(ink, mask=halo); base.paste(ink, mask=glow); folder = HERE.parent / mid; folder.mkdir(exist_ok=True); base.save(folder / "color.jpg", quality=93)
    (folder / "material.json").write_text(json.dumps({"id": mid, "source": "made for this project (materials/display-thermostat-blue/make.py)", "license": "made for this project", "color": "#ffffff", "roughness": 0.07, "size_m": [0.05, 0.05], "about": "Thermostat display, uv 0 to 1", "files": {"color": "color.jpg"}}, indent=2) + "\n")


draw("display-thermostat-blue", (150, 205, 255), True, 0.40, 0.046)
draw("display-thermostat-white", (236, 238, 240), False, 0.44, 0.036)
