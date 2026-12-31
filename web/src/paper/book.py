"""The paper of the log book in the shed (logbook.css), older and damper than the note on the fridge: cd web/src/paper && uv run --with numpy --with scipy --with pillow --with fonttools --with brotli book.py
Two pages at twice the size on the screen, 460 x 650 each, with transparent holes and worn corners. The lines are where the names go: ROWS of them, STEP apart, from TOP on. logbook.css counts on that.
With --cover it draws the cover for the 3D model instead (materials/paper-log-cover)."""
import io, sys
import numpy as np
from pathlib import Path
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy.ndimage import gaussian_filter as blur
from make import noise
S = 2; W, H = 460, 650; TOP, STEP, ROWS, DATE = 118, 42, 10, 312; HOLES = [31 + i * 28 for i in range(22)]; IN = 15
def soft(q, w): return 1 / (1 + np.exp(np.clip(-q / w, -60, 60)))
def leaf(side, seed):
    r = np.random.default_rng(seed); h, w = H * S, W * S; y, x = np.mgrid[0:h, 0:w].astype(float) / S; n = lambda s: noise(r, h, w, s * S); paper = np.ones((h, w, 1)) * np.array([237, 222, 189.0])
    inner = x if side > 0 else W - x; outer = W - inner                                   # from the rings, and from the edge that hands touch
    # age: yellow all over, brown where air and hands got to it
    paper -= (0.5 + 0.35 * n(60) + 0.12 * n(9))[..., None] * np.array([7, 11, 17.0]); edge = np.minimum(np.minimum(outer, y), H - y) + 5 * n(22); paper -= (np.exp(-np.clip(edge, 0, None) / 13))[..., None] * np.array([40, 54, 62.0]); paper -= (np.exp(-np.clip(edge, 0, None) / 55))[..., None] * np.array([15, 22, 30.0])
    shade = 1 + 0.010 * n(0.5) + 0.010 * n(2.5) + 0.013 * n(35) + 0.5 * np.gradient(n(24), axis=1); fiber = blur(r.standard_normal((h, w)), (0.6, 5)); shade += 0.007 * fiber / fiber.std()
    # printed lines, faded, and gone where water stood
    wet = [(W + 14 if side > 0 else -14, H - 30, 175, 120, 1.0), (70 if side > 0 else 390, -10, 120, 52, 0.7)]; ink = np.clip(0.75 + 0.2 * n(18) + 0.14 * n(0.8), 0.15, 1.1); fields = []
    for cx, cy, rx, ry, power in wet: fields.append((1 - np.hypot((x - cx) / rx, (y - cy) / ry) + 0.085 * n(26) + 0.03 * n(7), power)); ink *= 1 - 0.45 * power * soft(fields[-1][0], 0.03)
    wave = 0.4 * n(50); line = lambda q, k=0.55: np.exp(-((q + wave) / k) ** 2); rows = sum(line(y - TOP - STEP * i) for i in range(ROWS + 1)); within = soft(inner - 34, 1.5) * soft(outer - 9, 1.5); paper -= (rows * ink * within)[..., None] * np.array([92, 66, 36.0]) * 0.72
    upright = (line(x - DATE) + line(x - DATE - 3.2)) * soft(y - TOP + 26, 1) * soft(TOP + STEP * ROWS + 0.5 - y, 0.6); paper -= (upright * ink)[..., None] * np.array([38, 92, 84.0]) * 0.55
    # water that dried: lighter inside, with the dirt it carried in a dark rim, and an older, fainter rim within
    for f, power in fields:
        rim = np.exp(-np.clip(f, 0, None) / 0.045) * soft(f, 0.006) + 0.35 * np.exp(-(np.abs(f - 0.24 - 0.02 * n(12)) / 0.018) ** 2); paper -= (rim * power * np.clip(0.8 + 0.3 * n(14), 0.2, 1.4))[..., None] * np.array([44, 58, 66.0]); paper -= (soft(f, 0.02) * 0.4 * power)[..., None] * np.array([12, 20, 30.0]); shade += 0.02 * power * soft(f, 0.02) * n(6)
    # rust brown spots, and a crease across the corner that was always turned
    for _ in range(46): cx, cy, q = r.uniform(0, W), r.uniform(0, H), r.uniform(0.5, 2.6) ** 1.2; paper -= (np.exp(-((x - cx) ** 2 + (y - cy) ** 2) / q ** 2) * r.uniform(0.15, 0.75))[..., None] * np.array([52, 74, 82.0])
    d = (outer + y - 66 + 1.5 * n(30)) / 1.414; shade += (d < 40) * (-0.10 * np.exp(-(d / 0.7) ** 2) + 0.06 * np.exp(-((d - 1.5) / 1.1) ** 2)) - 0.035 * soft(-d, 1.2)
    shade -= 0.16 * np.exp(-inner / 15) + 0.05 * np.exp(-inner / 60)                        # it bends down to the rings
    for cx, cy, lx, ly, a in ((W - 40, 330, 44, 17, 1.2), (W - 60, 470, 30, 13, 0.7)):
        cx = cx if side > 0 else W - cx; u, v = (x - cx) * np.cos(a) + (y - cy) * np.sin(a), -(x - cx) * np.sin(a) + (y - cy) * np.cos(a); paper -= (np.exp(-(u / lx) ** 2 - (v / ly) ** 2) * np.clip(0.6 + 0.3 * n(4), 0, 1.4))[..., None] * np.array([24, 28, 28.0])
    paper = paper * shade[..., None]
    # the outline: corners worn round, edges a little frayed, square holes for the wire
    cx, cy = np.maximum(np.abs(x - W / 2) - (W / 2 - 1.6), 0), np.maximum(np.abs(y - H / 2) - (H / 2 - 1.6), 0); rough = 0.5 * n(3) + 0.5 * n(14); R = np.where(inner < W / 2, 7, np.where(y < H / 2, 17, 13)); qx, qy = np.abs(x - W / 2) - (W / 2 - 1.8 - R), np.abs(y - H / 2) - (H / 2 - 1.8 - R); d = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - R + rough * 0.55; alpha = soft(-d, 0.22)
    for q in HOLES: e = np.maximum(np.abs(inner - IN) - 3.6, np.abs(y - q) - 3.6) + 0.25 * rough; alpha *= soft(e, 0.2); paper -= (np.exp(-np.clip(e, 0, None) / 2.2))[..., None] * np.array([30, 36, 40.0])
    return Image.fromarray(np.dstack([np.clip(paper, 0, 255), alpha * 255]).astype(np.uint8), "RGBA")
def cover():
    """The cover for the 3D model: green pressboard, faded and stained, bare at the corners, with a paper label. 150 x 210 mm at 6 pixels each."""
    k = 6; W, H = 150, 210; r = np.random.default_rng(4); h, w = H * k, W * k; y, x = np.mgrid[0:h, 0:w].astype(float) / k; n = lambda s: noise(r, h, w, s * k); c = np.ones((h, w, 1)) * np.array([74, 92, 70.0])
    speck = np.clip(n(0.16) * 0.6 + n(0.5) * 0.5, -2, 2); c += (speck * 7 + n(1.6) * 2.5 + n(25) * 5)[..., None] * np.array([1, 1, 0.8]); c += np.clip(0.5 + 0.5 * n(40), 0, 1.4)[..., None] * np.array([14, 9, 6.0])      # pressed fibers, and the sun
    edge = np.minimum(np.minimum(W - x, y), H - y); corner = np.minimum(np.hypot(W - x, y), np.hypot(W - x, H - y)); worn = soft(1.1 - edge + 0.9 * n(1.2) + 0.9 * n(6) - 0.6, 0.18) + soft(6.5 - corner + 1.6 * n(1.5) + 1.2 * n(5), 0.4); worn = np.clip(worn, 0, 1)[..., None]; c = c * (1 - worn) + worn * (np.array([164, 142, 108.0]) + 9 * n(0.4)[..., None])
    for cx, cy, R in ((118, 176, 31), (34, 12, 24)): f = 1 - np.hypot(x - cx, y - cy) / R + 0.07 * n(6); c -= ((np.exp(-np.clip(f, 0, None) / 0.05) * soft(f, 0.01) * 17 + soft(f, 0.02) * 6) * np.clip(0.8 + 0.3 * n(3), 0, 1.4))[..., None]
    for _ in range(26): a, l, cx, cy = r.uniform(0, 3.1), r.uniform(3, 26), r.uniform(20, 150), r.uniform(0, 210); u, v = (x - cx) * np.cos(a) + (y - cy) * np.sin(a), -(x - cx) * np.sin(a) + (y - cy) * np.cos(a); c += (np.exp(-(v / 0.13) ** 2) * soft(l / 2 - np.abs(u), 0.6) * r.uniform(4, 20))[..., None]
    x0, y0, x1, y1 = 38, 42, 122, 86; q = np.maximum(np.abs(x - (x0 + x1) / 2) - (x1 - x0) / 2, np.abs(y - (y0 + y1) / 2) - (y1 - y0) / 2) + 0.25 * n(2); on = soft(-q, 0.06)[..., None]; paper = np.array([226, 208, 170.0]) * (1 + 0.012 * n(0.3) + 0.02 * n(9))[..., None] - (np.exp(q / 4) * np.clip(0.8 + 0.4 * n(5), 0, 1.6))[..., None] * np.array([34, 46, 54.0]); c = c * (1 - on) + paper * on - (np.exp(-(np.clip(q, 0, None) / 0.5)) * (q > 0) * 16)[..., None]
    pic = Image.fromarray(np.clip(c, 0, 255).astype(np.uint8)); ink = Image.new("L", pic.size); d = ImageDraw.Draw(ink); font = io.BytesIO(); f = TTFont(Path(__file__).parent / "../fonts/hand.woff2"); f.flavor = None; f.save(font)
    for text, size, at in (("Lawn log", 21, 61), ("sign when it's done", 8, 77)): font.seek(0); d.text((80 * k, at * k), text, fill=225, font=ImageFont.truetype(font, size * k), anchor="mm")
    d.line([(52 * k, 70.6 * k), (109 * k, 69.9 * k)], fill=170, width=3); ink = ink.rotate(1.4, center=(80 * k, 64 * k)).filter(ImageFilter.GaussianBlur(0.7)); pic.paste((44, 48, 72), (0, 0), ink); return pic
if __name__ == "__main__":
    here = Path(__file__).parent
    if "--cover" in sys.argv: out = here / "../../../materials/paper-log-cover"; out.mkdir(exist_ok=True); cover().save(out / "color.jpg", quality=90)
    else:
        for side, name in ((-1, "book-left"), (1, "book-right")): leaf(side, 31 + side).save(here / f"{name}.webp", quality=74, method=6, alpha_quality=80)
