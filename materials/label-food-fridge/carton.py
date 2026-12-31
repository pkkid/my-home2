"""The printed carton of the owner's usual soda, 12 cans in a long box, after the can drawn by retro.py. Writes web/src/upkeep/soda-box.webp.
Run from the repo: uv run --with pillow --with numpy materials/label-food-fridge/carton.py
One picture holds a long side (400 x 134 mm), the top (400 x 124), and an end (124 x 134), at 4 dots per millimeter."""
import numpy as np
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont
ROOT = Path(__file__).resolve().parents[2]; WHITE, GREEN, RED = "#eff1f3", "#0a7a45", "#dc1826"; FAT = "/usr/share/fonts/urw-base35/URWBookman-Demi.otf"; THIN = "/usr/share/fonts/urw-base35/NimbusSansNarrow-Bold.otf"
wrap = Image.open(ROOT / "materials/can-art-citrus/color.jpg").convert("RGB"); LOGO = wrap.crop((168, 262, 866, 912)); HILLS = wrap.crop((0, 940, 2048, 1100))


def logo(im, x, y, h): m = LOGO.resize((round(LOGO.width * h / LOGO.height), h), Image.LANCZOS); im.paste(m, (x, y)); return x + m.width
def words(im, t, font, color, x, y, h):
    """Words with letters h high, their upper left corner at x, y."""
    F = ImageFont.truetype(font, 400); L = Image.new("L", (int(F.getlength(t)) + 60, 700), 0); ImageDraw.Draw(L).text((20, 60), t, font=F, fill=255); L = L.crop(L.getbbox()); L = L.resize((round(L.width * h / L.height), h), Image.LANCZOS); im.paste(color, (x, y), L); return x + L.width


def can(h):
    """The can itself, seen from the front, rolled up from its wrap."""
    H, W = h, round(h * 0.066 / 0.122); a = np.asarray(wrap, float) / 255; x = (np.arange(W) + 0.5) / W * 2 - 1; ang = np.arcsin(x); u = ((512 + ang / (2 * np.pi) * 2048) % 2048).astype(int); v = ((np.arange(H) + 0.5) / H * 1159).astype(int); c = a[v][:, u]
    light = 0.62 + 0.38 * np.cos(ang + 0.35) + 0.25 * np.exp(-((ang + 0.6) / 0.13) ** 2); c = np.clip(c * light[None, :, None], 0, 1); im = Image.fromarray((c * 255).astype("uint8")); m = Image.new("L", (W, H), 0); d = ImageDraw.Draw(m); n = round(h * 0.055); d.polygon([(n * 0.6, 0), (W - n * 0.6, 0), (W, n), (W, H - n), (W - n * 0.7, H), (n * 0.7, H), (0, H - n), (0, n)], fill=255)
    g = ImageDraw.Draw(im); t = round(h * 0.022); g.rectangle((0, 0, W, t), fill="#c3c7ca"); g.rectangle((0, t, W, t + 1), fill="#7d8285"); g.rectangle((0, H - t, W, H), fill="#a9adb0"); return im, m


def ground(w, h, red, green):
    im = Image.new("RGB", (w, h), WHITE); d = ImageDraw.Draw(im); m = HILLS.resize((w, green), Image.LANCZOS); im.paste(m, (0, h - green)); d.rectangle((0, h - 14, w, h), fill=RED); d.rectangle((0, 0, w, red), fill=RED); return im


def cans(im, x, y, h, n, step):
    for i in range(n):
        c, m = can(h); s = Image.new("L", im.size, 0); s.paste(m.point(lambda v: v * 0.45), (x + i * step + 7, y + 7)); im.paste("#26342c", (0, 0), s.filter(ImageFilter.GaussianBlur(7))); im.paste(c, (x + i * step, y), m)


def long(h, red, green):
    im = ground(1600, h, red, green); e = logo(im, 36, red + 14, h - red - green - 12); x = e + 60
    n = words(im, "12", FAT, RED, x, red + 34, 170); words(im, "CANS", FAT, GREEN, n + 24, red + 36, 84); words(im, "12 FL OZ EACH", THIN, GREEN, n + 26, red + 146, 40); words(im, "CITRUS SODA", FAT, RED, x, red + 240, 52); cans(im, 1152, red + 18, h - red - 50, 2, 208); return im


side = long(536, 62, 96); top = long(496, 44, 84); end = ground(496, 536, 62, 84); logo(end, 74, 74, 326); words(end, "12 CANS", FAT, RED, 150, 412, 40)
all_ = Image.new("RGB", (1600, 1600), "#9a7a55"); all_.paste(side, (0, 0)); all_.paste(top, (0, 540)); all_.paste(end, (0, 1040)); all_.save(ROOT / "web/src/upkeep/soda-box.webp", quality=88, method=6)
