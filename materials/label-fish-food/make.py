"""The label that goes around a tin of fish food, with a made-up name.
    uv run -q --with numpy --with pillow --with scipy materials/label-fish-food/make.py"""
import importlib.util, math, pathlib, sys
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("labels", ROOT / "label-food-fridge/make.py"); L = importlib.util.module_from_spec(spec); sys.modules["labels"] = L; spec.loader.exec_module(L)
from make import noise, save
import make; make.SRC = "made for this project (materials/label-fish-food/make.py)"
W, H = 0.196, 0.049

s = L.Sheet(W, H, 1536, "#17646b"); s.rect(0, 0, W, 0.0065, "#f0a63a"); s.rect(0, H - 0.0035, W, 0.0035, "#f0a63a")


def fish(x, y, k, body, fin, way=1):
    w = [2 * math.pi * i / 40 for i in range(40)]
    s.poly([(x - way * k * 0.75, y), (x - way * k * 1.45, y + k * 0.48), (x - way * k * 1.28, y), (x - way * k * 1.45, y - k * 0.48)], fin); s.poly([(x - way * k * 0.35, y + k * 0.30), (x - way * k * 0.05, y + k * 0.68), (x + way * k * 0.35, y + k * 0.30)], fin)
    s.poly([(x + way * k * math.cos(a), y + k * 0.42 * math.sin(a) * (1 - 0.12 * math.cos(a))) for a in w], body); s.disk(x + way * k * 0.58, y + k * 0.07, k * 0.105, "#ffffff"); s.disk(x + way * k * 0.60, y + k * 0.07, k * 0.055, "#10242a")


for m in (W * 0.25, W * 0.75):                                        # the same on two sides
    s.text(m, 0.0345, "Little Fin", 0.0108, "#fdf3dc", "Black", slant=0.12, squeeze=0.9); fish(m + 0.002, 0.0225, 0.0098, "#f08a35", "#f6b64f"); s.text(m, 0.0098, "FLAKES FOR SMALL FISH", 0.0030, "#fdf3dc", "Bold")
for m in (0.004, W / 2):
    for k, (dx, y, r) in enumerate(((0, 0.012, 0.0014), (0.003, 0.018, 0.0009), (-0.002, 0.024, 0.0018), (0.002, 0.032, 0.0011), (-0.001, 0.038, 0.0008))): s.disk(m + dx, y, r, "#4f9aa0")
a = L.arr(s.done()); save("label-fish-food", {"color": "#ffffff", "roughness": 0.38, "size_m": [W, H], "texels_per_m": 7800, "about": "Label around a tin of fish food, made-up name"}, color=a)
