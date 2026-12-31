"""The print on the popcorn bag and on the box of popsicles, our own designs. Writes web/src/upkeep/snacks.webp.
Run from the repo: uv run --with pillow web/src/upkeep/snacks.py
At 4 dots per millimeter: the bag (130 x 200 mm) at 0, 0; the front of the box (180 x 100) at 528, 0; its end (100 x 100) at 528, 408."""
import math, random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
FAT, THIN = "/usr/share/fonts/urw-base35/URWBookman-Demi.otf", "/usr/share/fonts/urw-base35/NimbusSansNarrow-Bold.otf"; K = 2; im = Image.new("RGB", (1248 * K, 816 * K), "#ffffff"); d = ImageDraw.Draw(im); rnd = random.Random(4)


def words(t, font, size, x, y, fill, edge=None, wide=0): d.text((x * K, y * K), t, font=ImageFont.truetype(font, size * K), fill=fill, anchor="mm", stroke_width=wide * K, stroke_fill=edge)
def box(x0, y0, x1, y1, fill): d.rectangle((x0 * K, y0 * K, x1 * K - 1, y1 * K - 1), fill=fill)
def disc(x, y, r, fill): d.ellipse(((x - r) * K, (y - r) * K, (x + r) * K, (y + r) * K), fill=fill)


# The bag: red and white stripes, a yellow badge, and a heap of popcorn at the bottom
for i in range(13): box(i * 40, 0, i * 40 + 40, 800, "#c81e2b" if i % 2 == 0 else "#fbf4e4")
d.ellipse((34 * K, 210 * K, 486 * K, 480 * K), fill="#7a0f18"); d.ellipse((44 * K, 218 * K, 476 * K, 472 * K), fill="#f7c63a"); words("Popcorn", FAT, 92, 260, 322, "#c81e2b", "#fff7e0", 4); words("MOVIE NIGHT BUTTER", THIN, 38, 260, 405, "#7a0f18")
for _ in range(150):
    x, y = rnd.uniform(-10, 530), 800 - rnd.uniform(0, 1) ** 1.6 * (150 + 50 * math.sin(rnd.uniform(0, 3)))
    for c, r in (("#d9ae55", 21), ("#f6e3a8", 18), ("#fff6d6", 11)): disc(x + rnd.uniform(-6, 6), y + rnd.uniform(-6, 6), r, c)
words("THIS SIDE UP", THIN, 26, 260, 60, "#7a0f18", "#fbf4e4", 6)


def pop(x, y, s, color, light):
    d.rounded_rectangle(((x - 8 * s) * K, (y + 40 * s) * K, (x + 8 * s) * K, (y + 112 * s) * K), 7 * s * K, fill="#dcb77f"); d.rounded_rectangle(((x - 34 * s) * K, (y - 78 * s) * K, (x + 34 * s) * K, (y + 62 * s) * K), 32 * s * K, fill=color)
    for q in (-13, 13): d.rounded_rectangle(((x + (q - 5) * s) * K, (y - 50 * s) * K, (x + (q + 5) * s) * K, (y + 40 * s) * K), 5 * s * K, fill=light)


C = [("#d3182f", "#ee5c6c"), ("#f28a1c", "#ffbb66"), ("#7dbb2a", "#b2dd6d")]
def ice(x0, y0, w, h):
    for i in range(h): k = i / h; box(x0, y0 + i, x0 + w, y0 + i + 1, tuple(round(a + (b - a) * k) for a, b in zip((38, 128, 200), (190, 232, 248))))
    for _ in range(40): x, y, r = x0 + rnd.uniform(6, w - 6), y0 + rnd.uniform(6, h - 6), rnd.uniform(1.5, 4); disc(x, y, r, "#ffffff")
ice(528, 0, 720, 400); words("Porch Pops", FAT, 80, 788, 120, "#ffffff", "#14487c", 7); words("8 REAL FRUIT ICE POPS", THIN, 40, 788, 216, "#14487c"); words("CHERRY   ORANGE   LIME", THIN, 34, 788, 268, "#ffffff", "#14487c", 3); words("KEEP FROZEN", THIN, 26, 788, 356, "#14487c")
for i, (a, b) in enumerate(C): pop(1088 + i * 58 - 10, 190 + (i % 2) * 34, 0.95, a, b)
ice(528, 408, 400, 400); pop(728, 560, 1.35, *C[0]); words("Porch Pops", FAT, 54, 728, 756, "#ffffff", "#14487c", 5)
im.resize((1248, 816), Image.LANCZOS).save(Path(__file__).with_name("snacks.webp"), quality=88, method=6)
