#!/usr/bin/env python3
"""Draws the spines of the books on the cube shelves: original designs. The lettering is made of turned and mirrored letters, so there is nothing to read.
One picture holds all spines at real size. BOOKS is also read by the book assets.

    uv run -q --with pillow --with numpy --with scipy materials/book-spines-shelf/make.py
"""
import json, math, pathlib, random, subprocess
HERE = pathlib.Path(__file__).resolve().parent; W, H = 1.0, 0.54

# row -> [(thickness mm, height mm, depth mm, base color, ink color, style)]
BOOKS = {
 "tall": [(23, 280, 215, "dark-green", "cream", "band"), (24, 277, 212, "black", "silver", "panel"), (15, 272, 205, "yellow", "ink", "plain"), (21, 266, 210, "ink", "rust", "big"), (22, 262, 205, "black", "cream", "band"), (17, 258, 212, "navy", "pink", "big"), (19, 257, 200, "dark-green", "tan", "panel"),
          (12, 247, 205, "cream", "ink", "plain"), (20, 240, 196, "white", "brown", "big"), (18, 238, 200, "bone", "ink", "plain"), (20, 212, 160, "light-blue", "white", "band"), (15, 210, 158, "steel", "navy", "plain"), (17, 213, 155, "white", "blue", "band"), (27, 220, 165, "wine", "gold", "rule")],
 "thin": [(11.0, 268, 200, "red", "white", "plain"), (9.8, 262, 196, "red", "cream", "big"), (7.3, 262, 200, "white", "red", "plain"), (11.0, 258, 190, "coral", "white", "band"), (8.5, 255, 198, "white", "ink", "big"), (12.2, 256, 195, "light-blue", "navy", "plain"), (7.3, 252, 190, "green", "white", "plain"), (11.0, 250, 196, "sand-green", "dark-green", "big"), (9.8, 248, 188, "olive", "cream", "plain"), (14.6, 250, 192, "lime", "dark-green", "band"), (8.5, 246, 190, "cream", "rust", "plain"), (11.0, 244, 186, "green", "yellow", "plain"),
          (9.8, 243, 192, "cream", "green", "big"), (12.2, 242, 185, "teal", "cream", "plain"), (7.3, 240, 190, "white", "blue", "plain"), (15.9, 240, 180, "tan", "brown", "band"), (9.8, 238, 186, "bone", "ink", "plain"), (11.0, 236, 182, "mint", "dark-green", "big"), (8.5, 235, 180, "white", "orange", "plain"), (13.4, 234, 186, "cream", "navy", "plain"), (9.8, 232, 178, "white", "ink", "band"), (11.0, 230, 180, "bone", "red", "plain"), (9.8, 228, 176, "white", "purple", "plain"), (12.2, 226, 178, "yellow", "ink", "plain"), (8.5, 224, 170, "white", "teal", "big")],
 "leaning": [(9, 278, 214, "gray", "ink", "plain"), (10, 276, 212, "white", "ink", "big"), (7, 275, 210, "warm-gray", "white", "plain"), (12, 272, 212, "black", "white", "band"), (8, 270, 205, "bone", "brown", "plain"), (11, 268, 210, "white", "red", "big"), (9, 266, 204, "steel", "white", "plain"), (13, 262, 206, "orange", "white", "plain"), (8, 262, 200, "white", "navy", "plain"), (10, 256, 204, "sand-green", "white", "big"), (9, 254, 200, "cream", "ink", "plain"),
             (12, 250, 196, "green", "white", "band"), (8, 246, 200, "white", "green", "plain"), (14, 240, 190, "dark-green", "yellow", "big"), (9, 238, 186, "black", "azure", "plain"), (11, 232, 188, "navy", "orange", "plain"), (8, 230, 180, "white", "purple", "plain"), (10, 226, 184, "red", "white", "plain")],
 "series": [(20.6, 197, 137, "white", c, "series") for c in ("ink", "orange", "yellow", "blue", "teal", "azure", "orange", "red", "lime", "yellow", "purple", "coral", "red", "blue", "green")],
 "paperback": [(22, 206, 140, "brown", "gold", "rule"), (17, 204, 138, "ink", "orange", "big"), (24, 208, 142, "rust", "cream", "band"), (19, 203, 136, "dark-green", "tan", "plain"), (16, 206, 140, "navy", "azure", "big"), (23, 210, 145, "blue", "yellow", "big"), (20, 208, 140, "azure", "white", "band"), (25, 214, 146, "yellow", "red", "big"), (18, 210, 142, "white", "azure", "plain"), (21, 213, 145, "orange", "white", "band"), (19, 212, 140, "yellow", "navy", "big"), (17, 214, 142, "red", "white", "plain"), (22, 217, 146, "blue", "white", "band"), (20, 216, 144, "ink", "coral", "plain")],
 "flat": [(31, 230, 170, "teal", "cream", "big"), (24, 224, 168, "bone", "rust", "band"), (30, 215, 160, "coral", "white", "plain"), (25, 205, 150, "sand", "ink", "big")]}
PLACE = {"tall": (0.004, 0.004), "thin": (0.292, 0.004), "leaning": (0.606, 0.004), "series": (0.004, 0.300), "paperback": (0.330, 0.300), "flat": (0.630, 0.300)}
COVER = (0.810, 0.300, 0.150, 0.205)                         # the front of the top book of the flat pile: left, top, width, height


def at(row, i):
    """Left edge and top of one spine in the picture, in meters."""
    return PLACE[row][0] + sum(b[0] + 1.2 for b in BOOKS[row][:i]) / 1000, PLACE[row][1]


def draw():
    import importlib.util, numpy as np
    from PIL import Image, ImageDraw, ImageFont
    from scipy import ndimage as nd
    s = importlib.util.spec_from_file_location("m", HERE.parent / "wood-black-brown-foil/make.py"); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); col = lambda k: m.PALETTE[k][1]
    S = 4096; im = Image.new("RGB", (S, round(S * H)), "#777"); rnd = random.Random(7); fonts = [subprocess.run(["fc-match", "-f", "%{file}", f], capture_output=True, text=True).stdout for f in ("Montserrat:bold", "Libertinus Serif", "Montserrat:medium", "Open Sans:bold", "DejaVu Sans Condensed:bold")]
    def lettering(length, height, ink, font, words):
        """A line of turned letters, as a mask."""
        out = Image.new("L", (round(length), round(height * 1.3)), 0); f = ImageFont.truetype(font, round(height)); x = 0
        for w in range(words):
            for _ in range(rnd.randint(3, 8)):
                c = rnd.choice("RGFEKQPLJTYVUNSZDB"); b = Image.new("L", (round(height * 1.1), round(height * 1.3)), 0); ImageDraw.Draw(b).text((height * 0.55, height * 0.65), c, font=f, fill=255, anchor="mm"); b = b.transpose(rnd.choice((Image.FLIP_LEFT_RIGHT, Image.FLIP_TOP_BOTTOM, Image.ROTATE_180))); adv = f.getlength(c) + height * 0.06
                if x + adv > length: return out, x
                out.paste(255, (round(x - (height * 1.1 - adv) / 2), 0), b); x += adv
            x += height * 0.4
        return out, x
    def spine(row, i):
        t, h, d, base, ink, style = BOOKS[row][i]; n, k = round(h / 1000 * S), round(t / 1000 * S); a = Image.new("RGB", (n, k), col(base)); g = ImageDraw.Draw(a); c = col(ink); X = lambda f: round(f * n)
        def put(x0, x1, size, words, color=c, font=None, v=0.5):
            q, used = lettering((x1 - x0) * n, size * k, color, font or rnd.choice(fonts), words); a.paste(Image.new("RGB", q.size, color), (round(x0 * n + max(0, ((x1 - x0) * n - used) / 2)), round(k * v - q.size[1] / 2)), q)
        if style == "band": u = rnd.uniform(0.12, 0.2); g.rectangle([X(u), 0, X(u + 0.14), k], fill=c); g.rectangle([X(0.93), 0, X(0.955), k], fill=c); put(u + 0.19, 0.88, 0.52, 3)
        elif style == "panel": g.rectangle([X(0.10), round(k * 0.12), X(0.62), round(k * 0.88)], outline=c, width=max(2, k // 28)); put(0.13, 0.60, 0.42, 2); put(0.72, 0.92, 0.32, 1)
        elif style == "big": put(0.06, 0.70, 0.72, 2, font=fonts[rnd.choice((0, 3, 4))]); put(0.76, 0.93, 0.34, 1)
        elif style == "rule":
            for f in (0.06, 0.09, 0.30, 0.33, 0.90, 0.93): g.rectangle([X(f), 0, X(f) + max(2, k // 40), k], fill=c)
            put(0.36, 0.87, 0.40, 2, font=fonts[1])
        elif style == "series":
            g.rectangle([0, 0, X(0.10), k], fill=col("ink")); g.rectangle([X(0.10), 0, X(0.26), k], fill=c); r = k * 0.30; g.ellipse([X(0.18) - r, k / 2 - r, X(0.18) + r, k / 2 + r], fill=col("white")); put(0.30, 0.74, 0.62, 2, font=fonts[0], color=col("ink")); g.rectangle([X(0.80), 0, X(0.90), k], fill=c); g.rectangle([X(0.90), 0, n, k], fill=col("ink")); g.polygon([(X(0.755), k * 0.2), (X(0.79), k * 0.5), (X(0.755), k * 0.8)], fill=c)
        else: put(0.08, 0.64, 0.46, 3); g.rectangle([X(0.90), round(k * 0.25), X(0.90) + round(k * 0.5), round(k * 0.75)], fill=c)
        x, y = at(row, i); im.paste(a.rotate(-90, expand=True), (round(x * S), round(y * S)))
    for row in BOOKS:
        for i in range(len(BOOKS[row])): spine(row, i)
    x, y, w, h = (v * S for v in COVER); g = ImageDraw.Draw(im); g.rectangle([x, y, x + w, y + h], fill=col("sand")); r = np.random.default_rng(5)      # cover: overlapping patchwork leaves
    for j in range(5):
        for i in range(4):
            cx, cy = x + w * (0.20 + 0.20 * i), y + h * (0.36 + 0.125 * j); q = w * 0.092; a = 45 if (i + j) % 2 else -45; leaf = [(math.cos(t) * q * 1.05 * (1 if abs(math.sin(t)) < 2 else 1), math.sin(t) * q * 0.52 * (1 - 0.2 * math.cos(t))) for t in np.linspace(0, 2 * math.pi, 40)]; ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a)); g.polygon([(cx + u * ca - v * sa, cy + u * sa + v * ca) for u, v in leaf], fill=col(("teal", "coral", "ink", "sand-green", "rust")[(i * 2 + j) % 5])); g.line([(cx - q * ca, cy - q * sa), (cx + q * ca, cy + q * sa)], fill=col("sand"), width=5)
    for v, sz, words in ((0.12, 0.085, 1), (0.215, 0.040, 3)):
        q, used = lettering(w * 0.8, h * sz, "", fonts[0 if words == 1 else 2], words); im.paste(Image.new("RGB", q.size, col("ink")), (round(x + (w - used) / 2), round(y + h * v - q.size[1] / 2)), q)
    a = np.asarray(im.resize((2048, round(2048 * H)), Image.LANCZOS), float); q = nd.gaussian_filter(r.normal(size=a.shape[:2]), (12, 1.0)); a = a * (1 + 0.010 * (q / q.std())[..., None]) + 2; Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(HERE / "color.jpg", quality=93, subsampling=0)
    (HERE / "material.json").write_text(json.dumps({"id": "book-spines-shelf", "source": "drawn by make.py, original designs without readable text", "license": "made for this project", "size_m": [W, H], "roughness": 0.36, "files": {"color": "color.jpg"}}, indent=2) + "\n")
    out = HERE.parent / "paper-cover-plain"; out.mkdir(exist_ok=True); a = np.full((512, 512, 3), 128.0)      # plain covers in the same colors, 0.3 m per field
    for i, c in m.PALETTE.values(): j, k = divmod(i, 8); a[j * 64:(j + 1) * 64, k * 64:(k + 1) * 64] = m.rgb(c)
    Image.fromarray(a.astype(np.uint8)).save(out / "color.jpg", quality=96, subsampling=0); (out / "material.json").write_text(json.dumps({"id": "paper-cover-plain", "source": "drawn by materials/book-spines-shelf/make.py", "license": "made for this project", "note": "Plain colors, 0.3 m each, in the order of PALETTE in materials/wood-black-brown-foil/make.py", "size_m": [2.4, 2.4], "roughness": 0.36, "files": {"color": "color.jpg"}}, indent=2) + "\n")


if __name__ == "__main__": draw()
