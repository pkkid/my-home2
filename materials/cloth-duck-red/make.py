"""Dyed duck cloth for the cornhole bags, red and navy, from the weave of materials/cloth-canvas-natural. Run: uv run --with pillow --with numpy materials/cloth-duck-red/make.py"""
import json, pathlib
import numpy as np
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent; FROM = HERE.parent / "cloth-canvas-natural"
lin = lambda c: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4); srgb = lambda c: np.where(c <= 0.0031308, c * 12.92, 1.055 * np.clip(c, 0, None) ** (1 / 2.4) - 0.055)
weave = lin(np.asarray(Image.open(FROM / "color.jpg").convert("RGB"), dtype=float) / 255).mean(2); weave /= weave.mean()
for name, dye, about in (("cloth-duck-red", "#9c2b27", "Brick red duck cloth, washed a few times"), ("cloth-duck-navy", "#27395c", "Navy duck cloth, washed a few times")):
    to = HERE.parent / name; to.mkdir(exist_ok=True); c = lin(np.array([int(dye[i:i + 2], 16) for i in (1, 3, 5)]) / 255)
    k = np.clip(weave, 0.35, 1.9) ** 1.5; pic = c[None, None] * k[..., None] / k.mean(); pic = pic * 0.94 + 0.06 * c.mean() * k[..., None] / k.mean()          # the dye does not reach the high threads evenly
    Image.fromarray((srgb(pic).clip(0, 1) * 255 + 0.5).astype(np.uint8)).save(to / "color.jpg", quality=92); (to / "normal.jpg").write_bytes((FROM / "normal.jpg").read_bytes())
    (to / "material.json").write_text(json.dumps(dict(id=name, about=about, source="made for this project (materials/cloth-duck-red/make.py)", license="Original work", color="#ffffff", size_m=[0.055, 0.055], texels_per_m=9309, roughness=0.92, normal_strength=0.7, sheen=0.12, files=dict(color="color.jpg", normal="normal.jpg")), indent=2) + "\n")
