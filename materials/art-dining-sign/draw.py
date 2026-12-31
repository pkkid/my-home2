"""The sign beside the bay: white boards, a green leaf wreath, "Friends FAITH Family" in it. Drawn again after the real one. The photo under the clip is a landscape (Poly Haven, CC0).
uv run -q --with pillow --with numpy materials/art-dining-sign/draw.py"""
import math, pathlib, random, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps
HERE = pathlib.Path(__file__).parent; W, H, S = 1050, 705, 3; rng = random.Random(4); n = np.random.default_rng(3)
a = np.full((H * S // 3, W * S // 3, 3), (238, 236, 231.)); g = n.standard_normal((H, 1, 1)) * 1.6 + n.standard_normal((H, W, 1)) * 1.2; im = Image.fromarray(np.clip(a + g, 0, 255).astype("uint8")).resize((W * S, H * S), Image.BICUBIC); d = ImageDraw.Draw(im)
for k in (1, 2, 3): y = k * H * S // 4; d.line([(0, y), (W * S, y)], fill="#b9b6af", width=6); d.line([(0, y + 6), (W * S, y + 6)], fill="#fbfaf7", width=4)
cx, cy, rx, ry = 715 * S, 352 * S, 208 * S, 268 * S; greens = ["#6f8a66", "#8ba483", "#5c7758", "#a3b59a", "#7c9575"]
d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], outline="#7d7a5e", width=9)
for k in range(150):
    t = math.tau * k / 150 + rng.uniform(-.02, .02); px, py = cx + rx * math.cos(t), cy + ry * math.sin(t); along = math.atan2(ry * math.cos(t), -rx * math.sin(t)); out = along + rng.choice((-1, 1)) * rng.uniform(.45, .85); L = rng.uniform(44, 66) * S; w = L * .19; col = rng.choice(greens); ux, uy = math.cos(out), math.sin(out)
    P = [(px + ux * L * q - uy * s * w * math.sin(math.pi * q ** .8), py + uy * L * q + ux * s * w * math.sin(math.pi * q ** .8)) for s, qs in ((1, [i / 10 for i in range(11)]), (-1, [1 - i / 10 for i in range(11)])) for q in qs]; d.polygon(P, fill=col); d.line([(px, py), (px + ux * L * .9, py + uy * L * .9)], fill="#4d6549", width=3)
F = lambda pats, size: ImageFont.truetype(next(str(p) for q in pats for p in sorted(pathlib.Path("/usr/share/fonts").rglob(q)) if p.suffix in (".ttf", ".otf")), size * S)
script = ["Z003*", "URWChancery*", "*Script*.ttf", "LiberationSerif-Italic.ttf", "DejaVuSerif-Italic*.ttf", "*Italic*.ttf"]; plain = ["LiberationSerif-Regular.ttf", "DejaVuSerif.ttf", "NotoSerif-Regular.ttf", "*Serif*.ttf", "*Regular.ttf"]
for text, f, y in (("Friends", F(script, 92), 245), ("FAITH", F(plain, 78), 352), ("Family", F(script, 92), 455)): d.text((cx, y * S), text, font=f, fill="#3a3a38", anchor="mm")
pic = ImageOps.fit(Image.open(HERE.parent.parent / "media/tv-slides/landscape-08.jpg").convert("RGB"), (270 * S, 180 * S), Image.LANCZOS); im.paste("#c9c6bf", (103 * S, 263 * S, 385 * S, 455 * S)); im.paste("#f6f4ef", (100 * S, 258 * S, 382 * S, 450 * S)); im.paste(pic, (106 * S, 264 * S))
im.resize((W, H), Image.LANCZOS).save(HERE / "color.jpg", quality=93)
