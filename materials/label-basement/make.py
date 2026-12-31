"""Paper in the basement, all our own design: two old cards on the network board, of which only a neutral title and a year can be read, the list of rooms inside the door of the electric panel (at 0.85 of its size), and the numbers beside its breakers (at 1.5).
The small print is blocks and lines, and the pen strokes are no letters. The same script writes digits-lock, the ring of numbers on the wheels of the shed lock.
Run: uv run -q --with numpy --with pillow --with scipy --with fonttools --with brotli materials/label-basement/make.py"""
import io, json, math, pathlib, random
import numpy as np
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy.ndimage import gaussian_filter

HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parents[1]; W, H = .42, .32; K = 2600; Q = 2      # drawn twice as large
f = TTFont(ROOT / "web/src/fonts/hand.woff2"); f.flavor = None; raw = io.BytesIO(); f.save(raw)
def hand(mm): return ImageFont.truetype(io.BytesIO(raw.getvalue()), round(mm / 1000 * K * Q))
def print_(mm, bold=True): return ImageFont.truetype(f"/usr/share/fonts/open-sans/OpenSans-{'Bold' if bold else 'Regular'}.ttf", round(mm / 1000 * K * Q))
def cloud(shape, s, seed): a = gaussian_filter(np.random.default_rng(seed).standard_normal(shape), s, mode="wrap"); return a / a.std()


def card(w, h, paper, ink, title, sub, year, seed, rows):
    """A printed form, filled in by pen, that has hung there for half a century."""
    n, m = round(w * K * Q), round(h * K * Q); r = random.Random(seed); im = Image.new("RGB", (n, m), paper); d = ImageDraw.Draw(im); p = lambda x: round(x * K * Q); mid = lambda y, t, font, c=ink: d.text((n / 2, p(y)), t, font=font, fill=c, anchor="mm")
    d.rectangle((p(.007), p(.007), n - p(.007), m - p(.007)), outline=ink, width=p(.0004)); mid(.0165, title, print_(6.6)); mid(.0255, sub, print_(3.3, False)); d.text((n - p(.014), p(.0385)), year, font=hand(15), fill="#27304f", anchor="rm")
    def small(x, y, length):                                 # small print: worn blocks, no letters
        while length > 0: q = r.uniform(.002, .007); d.rectangle((p(x), p(y - .0006), p(x + min(q, length)), p(y + .0006)), fill=ink); x += q + .0014; length -= q + .0014
    def pen(x, y, length, size):                             # loops and waves of a pen
        pts = []; t = 0; a, b = r.uniform(2.2, 3.4), r.uniform(0, 6)
        while t < 1: pts.append((p(x + length * t + size * .35 * math.sin(t * length * 700)), p(y + size * (.55 * math.sin(t * length * 700 + 1.2) * (.6 + .4 * math.sin(a * t * 9 + b)) - .25 * math.sin(t * 5 + b))))); t += .0015 / max(length, .02)
        d.line(pts, fill="#2b355a", width=p(.00055), joint="curve")
    y = .046; small(.014, .0385, w * .42)
    for k in range(rows):
        L = r.uniform(.018, .034); small(.014, y + .004, L); d.line((p(.017 + L), p(y + .0055), n - p(.014), p(y + .0055)), fill=ink, width=p(.00022))
        if r.random() < .8: pen(.021 + L, y + .0015, r.uniform(.25, .6) * (w - .035 - L), .0032)
        y += (h - .060) / rows
    small(.014, h - .0115, w * .5); a = np.asarray(im.filter(ImageFilter.GaussianBlur(1.6))).astype(np.float32) / 255; g = np.array([int(paper[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32); a = g + (a - g) * (.80 + .10 * cloud((m, n), 60, seed))[..., None]
    yy, xx = np.mgrid[0:m, 0:n].astype(np.float32); e = np.minimum(np.minimum(xx, n - xx), np.minimum(yy, m - yy)) / K / Q; a = a * (1 - .20 * np.exp(-e / .006) - .035 * cloud((m, n), 40, seed + 1) - .018 * cloud((m, n), 3, seed + 2))[..., None]
    fold = np.exp(-((yy - m * .52 - 6 * cloud((1, n), 90, seed + 3)) / 5) ** 2); a = a * (1 - .16 * fold)[..., None] + .05 * np.exp(-((yy - m * .52 - 12) / 5) ** 2)[..., None]
    c = np.hypot(xx - n * .93, yy - m * 1.02) / K / Q; c = c + .003 * cloud((m, n), 70, seed + 4); a = a * (1 - (.05 * (c < .045) + .11 * np.exp(-((c - .045) / .0014) ** 2)) * (c < .06))[..., None]; return a


def rooms():
    """The list inside the panel door, written by hand, in the same two columns as the breakers. Its lines are 34.5 mm apart like them, and the first one starts at 40.25 mm."""
    S = .85; w, h = .150, .3585; p = lambda x: round(x * K * Q * S); n, m = p(w), p(h); im = Image.new("RGB", (n, m), "#eceae1"); d = ImageDraw.Draw(im); ink = "#5b6468"; d.rectangle((p(.004), p(.004), n - p(.004), m - p(.004)), outline=ink, width=p(.0004)); d.text((n / 2, p(.0135)), "CIRCUITS", font=print_(6 * S), fill=ink, anchor="mm")
    d.text((n / 2, p(.0292)), "Main: whole house", font=hand(11 * S), fill="#26304a", anchor="mm"); d.line((n / 2, p(.04025), n / 2, m - p(.0077)), fill=ink, width=p(.0003)); r = random.Random(4)
    for k in range(10):
        y = .04025 + k * .0345; d.line((p(.004), p(y), n - p(.004), p(y)), fill=ink, width=p(.0003))
        for s in (0, 1) if k < 9 else ():
            i = 2 * k + s; t = LIST[i].split("|"); x = .0065 + s * .0715; d.text((p(x), p(y + .0173)), str(i + 1), font=print_(6.6 * S), fill="#26282b", anchor="lm")
            for j, q in enumerate(t): d.text((p(x + .0125 + r.uniform(0, .001)), p(y + (.0173 if len(t) < 2 else .0105 + .0135 * j) + r.uniform(-.0006, .0006))), q, font=hand(11.4 * S), fill="#26304a", anchor="lm")
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(1.2))).astype(np.float32) / 255; return a * (1 - .02 * cloud((m, n), 40, 9) - .008 * cloud((m, n), 2, 8))[..., None]


def number(k):
    """A white sticker with the number of a breaker, a little larger than what is cut out of it."""
    n, m = round(.0262 * K * Q), round(.0214 * K * Q); im = Image.new("RGB", (n, m), "#efeee8"); d = ImageDraw.Draw(im); d.text((.01275 * K * Q, .0105 * K * Q), str(k), font=print_(15), fill="#191a1c", anchor="mm"); return np.asarray(im).astype(np.float32) / 255


LIST = ["Kitchen", "Main|bedroom", "Dining", "Main bath", "Nook", "Office", "Laundry,|small bath", "Loft", "Craft room", "Hall bath", "Foyer,|stairs", "Back|bedroom", "Garage", "Front|bedroom", "Living", "Outdoors", "Basement", "(spare)"]      # the same order as ROOMS in web/server/power.ts


def save(folder, a, size, note, rough):
    folder.mkdir(exist_ok=True); im = Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)); im.save(folder / "color.jpg", quality=90, subsampling=0, optimize=True)
    (folder / "material.json").write_text(json.dumps({"id": folder.name, "note": note + ". Made by materials/label-basement/make.py", "source": "made for this project", "license": "Original work", "color": "#ffffff", "roughness": rough, "size_m": size, "texels_per_m": round(im.width / size[0]), "files": {"color": "color.jpg"}}, indent=2) + "\n")


if __name__ == "__main__":
    a = np.ones((round(H * K * Q), round(W * K * Q), 3), np.float32) * .85      # yellow card in the upper left corner, brown one below, the list on the right
    for x, y, c in ((0, 0, card(.250, .185, "#e3bd33", "#4b4326", "ELECTRIC WIRING PERMIT", "post this card where it can be seen", "1970", 11, 7)), (0, .188, card(.180, .130, "#b99565", "#4e3a25", "PERMIT FOR FUEL OIL", "keep this card near the burner", "1971", 23, 5)), (.268, 0, rooms()), *((.185 + .0262 * (k % 3), .190 + .0214 * (k // 3), number(k + 1)) for k in range(17))): i, j = round(y * K * Q), round(x * K * Q); a[i:i + c.shape[0], j:j + c.shape[1]] = c
    im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).resize((round(W * K), round(H * K)), Image.LANCZOS); save(HERE, np.asarray(im) / 255, [W, H], "Old cards and the list of circuits, our own design", .7)
    n, m = 1280, 128; im = Image.new("RGB", (n, m), "#17181a"); d = ImageDraw.Draw(im)      # ten numbers side by side, once around a wheel
    for k in range(10): d.text((k * 128 + 64, 62), str(k), font=ImageFont.truetype("/usr/share/fonts/open-sans/OpenSans-Bold.ttf", 104), fill="#eeeae0", anchor="mm"); d.line((k * 128, 0, k * 128, m), fill="#050506", width=7)
    save(ROOT / "materials/digits-lock", np.asarray(im.resize((640, 64), Image.LANCZOS)) / 255, [.0785, .008], "White numbers 0 to 9 on black, once around the wheel of a lock", .42)
