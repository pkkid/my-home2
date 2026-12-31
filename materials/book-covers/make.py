"""Draws the covers of the seven living room books, original designs with invented titles, and the edges of their pages.

    uv run -q --with pillow --with numpy --with scipy materials/book-covers/make.py

One picture holds all books at real scale: each area is a spine (left) and a front cover. `BOOKS` is also read by the book assets."""
import json, math, pathlib, subprocess
HERE = pathlib.Path(__file__).resolve().parent
W, H = 1.0, 0.625                                              # size of the whole picture in meters
#        height, width, thickness, left, top (of the area, in meters)
BOOKS = {"tide": (0.32, 0.26, 0.034, 0.006, 0.006), "house": (0.305, 0.24, 0.028, 0.312, 0.006), "clay": (0.285, 0.225, 0.026, 0.592, 0.006), "orchard": (0.24, 0.17, 0.029, 0.006, 0.34),
         "ferry": (0.205, 0.14, 0.036, 0.217, 0.34), "cedar": (0.198, 0.132, 0.03, 0.405, 0.34), "heron": (0.19, 0.128, 0.04, 0.579, 0.34)}
CLOTH = {"tide": "#d9d2c3", "house": "#4c5a4b", "clay": "#a8654a", "orchard": "#34455a", "ferry": "#b58a45", "cedar": "#7f8f84", "heron": "#5b3942"}
PLAIN = {k: (0.77 + 0.03 * i, 0.35, 0.026, 0.26) for i, k in enumerate(BOOKS)}      # left, top, width, height of plain cloth for the back covers


def draw():
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
    from scipy import ndimage as nd
    S = 4096; px = lambda m: m * S; im = Image.new("RGB", (S, round(S * H)), "#888"); d = ImageDraw.Draw(im); r = np.random.default_rng(5)
    def font(name, mm): return ImageFont.truetype(subprocess.run(["fc-match", "-f", "%{file}", name], capture_output=True, text=True).stdout, round(px(mm / 1000)))
    serif, light, medium = "Libertinus Serif Display", "Montserrat:light", "Montserrat:medium"
    for k, (h, w, t, x, y) in BOOKS.items():
        p = 0.004; d.rectangle([px(x - p), px(y - p), px(x + w + t + p), px(y + h + p)], fill=CLOTH[k]); a, b, c, e = PLAIN[k]; d.rectangle([px(a), px(b), px(a + c), px(b + e)], fill=CLOTH[k])
    def text(k, s, f, u, v, color, track=0.0, anchor="mm", target=None):        # u, v in meters on the front cover
        h, w, t, x, y = BOOKS[k]; g = target or d; X, Y = px(x + t + u), px(y + v); ws = [f.getlength(c) + px(track) for c in s]; X -= sum(ws) / 2 if anchor[0] == "m" else 0
        for c, q in zip(s, ws): g.text((X, Y), c, font=f, fill=color, anchor="l" + anchor[1]); X += q
    def spine(k, s, f, color, track=0.0, bars=True):
        h, w, t, x, y = BOOKS[k]; n = round(px(h)); m = Image.new("L", (n, round(px(t))), 0); g = ImageDraw.Draw(m); ws = [f.getlength(c) + px(track) for c in s]; X = (n - sum(ws)) / 2
        for c, q in zip(s, ws): g.text((X, m.size[1] / 2), c, font=f, fill=255, anchor="lm"); X += q
        if bars:
            for q in (0.055, 0.945): g.rectangle([n * q - px(0.0006), 0, n * q + px(0.0006), m.size[1]], fill=255)
        m = m.rotate(-90, expand=True); im.paste(Image.new("RGB", m.size, color), (round(px(x)), round(px(y))), m)
    def hills(box, sky, colors, seed, rough=1.0, sun=None):
        x0, y0, x1, y1 = [round(px(v)) for v in box]; n, m = x1 - x0, y1 - y0; q = np.random.default_rng(seed); a = np.zeros((m, n, 3)); top, low = [np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)]) for c in sky]; a[:] = top + (low - top) * np.linspace(0, 1, m)[:, None, None]
        yy, xx = np.mgrid[0:m, 0:n]
        if sun: cx, cy, rad, col = sun; dd = np.hypot(xx - cx * n, yy - cy * m) - rad * n; a = np.where((dd < 0)[..., None], np.array([int(col[i:i + 2], 16) for i in (1, 3, 5)]), a)
        for i, c in enumerate(colors):
            line = sum(q.normal() * np.sin(np.arange(n) / n * math.pi * 2 * f * q.uniform(0.7, 1.3) + q.uniform(0, 7)) / f for f in (0.7, 1.6, 3.1, 6.3)) * 0.045 * rough; lev = (0.40 + 0.55 * i / len(colors) + line) * m; col = np.array([int(c[j:j + 2], 16) for j in (1, 3, 5)]); shade = 1 + 0.10 * np.clip((yy - lev) / (0.35 * m), 0, 1); a = np.where((yy > lev)[..., None], col * shade[..., None], a)
        g = nd.gaussian_filter(q.normal(size=(m, n)), 1.2); a += (g / g.std() * 3.2)[..., None]; im.paste(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), (x0, y0))
    # Low Tide: pale linen with a printed coast
    h, w, t, x, y = BOOKS["tide"]; hills((x + t + 0.03, y + 0.075, x + t + w - 0.03, y + 0.245), ("#dfe3df", "#e9ddc9"), ["#b9c4c4", "#93a7ad", "#6d8794", "#4e6a78", "#cdb893", "#b89c74"], 3, 0.8, (0.7, 0.24, 0.06, "#f0e6cf"))
    text("tide", "LOW TIDE", font(serif, 17), 0.13, 0.047, "#3c4a50", 0.004); text("tide", "GARDENS AT THE EDGE OF THE SEA", font(light, 5.2), 0.13, 0.272, "#4f5a5e", 0.0012); spine("tide", "LOW TIDE", font(serif, 14), "#3c4a50", 0.003)
    # The Quiet House: green cloth, thin branches
    h, w, t, x, y = BOOKS["house"]; q = np.random.default_rng(11); cream = "#d8d2bd"
    for i in range(7):
        bx, by = x + t + 0.03 + i * 0.03, y + h - 0.02; top = y + 0.115 + 0.03 * q.random(); pts = [(px(bx + 0.006 * math.sin(s * 2.2 + i)), px(by + (top - by) * s)) for s in np.linspace(0, 1, 40)]; d.line(pts, fill=cream, width=round(px(0.0007)), joint="curve")
        for j in range(3, 38, 3):
            X, Y = pts[j]; side = 1 if j % 2 else -1; L = px(0.017 * (1.1 - j / 60)); an = -0.95; lf = []
            for s in np.linspace(0, 1, 12): lf.append((s * L, 0.17 * L * math.sin(math.pi * s ** 0.8)))
            lf += [(a, -b) for a, b in lf[::-1]]; d.polygon([(X + side * (a * math.cos(an) - b * math.sin(an)), Y + a * math.sin(an) + b * math.cos(an)) for a, b in lf], outline=cream, fill=cream if (i + j) % 4 == 0 else None)
    text("house", "The Quiet House", font(serif, 20), 0.12, 0.055, cream); text("house", "ROOMS AND THEIR LIGHT", font(light, 4.8), 0.12, 0.08, cream, 0.0016); spine("house", "The Quiet House", font(serif, 14), cream)
    # Clay and Kiln: arches
    h, w, t, x, y = BOOKS["clay"]; cols = ["#e3d3b8", "#7d4433", "#d79a6c", "#efe4d0"]
    for i in range(3):
        for j in range(3):
            cx, cy = x + t + 0.05 + 0.0625 * i, y + 0.135 + 0.055 * j
            for n in range(4 if (i + j) % 2 else 3): R = 0.026 - 0.0065 * n; c = cols[(n + i + 2 * j) % 4]; d.pieslice([px(cx - R), px(cy - R), px(cx + R), px(cy + R)], 180, 360, fill=c); d.rectangle([px(cx - R), px(cy - 0.0002), px(cx + R), px(cy + 0.016)], fill=c)
    text("clay", "CLAY & KILN", font(medium, 11), 0.1125, 0.052, "#efe4d0", 0.003); text("clay", "a potter's notebook", font(serif, 8), 0.1125, 0.074, "#efe4d0"); spine("clay", "CLAY & KILN", font(medium, 9), "#efe4d0", 0.002)
    # North of the Orchard: night fields and a moon
    h, w, t, x, y = BOOKS["orchard"]; hills((x + t, y, x + t + w + 0.004, y + h + 0.004), ("#34455a", "#51677a"), ["#435a68", "#3d5557", "#4e6353", "#6f7a55", "#39483f"], 8, 1.1, (0.74, 0.40, 0.085, "#e6dcc0"))
    text("orchard", "NORTH OF", font(light, 7), 0.085, 0.03, "#ece4cf", 0.003); text("orchard", "The Orchard", font(serif, 19), 0.085, 0.052, "#ece4cf"); text("orchard", "A NOVEL", font(light, 4), 0.085, 0.222, "#ece4cf", 0.002); spine("orchard", "North of the Orchard", font(serif, 12), "#ece4cf")
    # A Winter Ferry: waves
    h, w, t, x, y = BOOKS["ferry"]
    for i in range(9):
        Y = y + 0.105 + i * 0.0105; d.line([(px(x + t + 0.002 + s * (w - 0.004)), px(Y + 0.0024 * math.sin(s * 22 + i * 1.1))) for s in np.linspace(0, 1, 160)], fill="#33424c" if i % 3 else "#efe6d2", width=round(px(0.0016)))
    text("ferry", "A Winter", font(serif, 17), 0.07, 0.04, "#2c3a44"); text("ferry", "Ferry", font(serif, 17), 0.07, 0.06, "#2c3a44"); spine("ferry", "A WINTER FERRY", font(medium, 8.5), "#2c3a44", 0.0015)
    text("cedar", "Salt", font(serif, 18), 0.066, 0.06, "#f0ebdc"); text("cedar", "and Cedar", font(serif, 18), 0.066, 0.082, "#f0ebdc"); spine("cedar", "Salt and Cedar", font(serif, 13), "#f0ebdc")
    text("heron", "THE GLASS", font(medium, 9), 0.064, 0.06, "#dcc48e", 0.002); text("heron", "HERON", font(medium, 9), 0.064, 0.074, "#dcc48e", 0.002); spine("heron", "THE GLASS HERON", font(medium, 9), "#dcc48e", 0.0015)
    im = im.resize((2048, 1280), Image.LANCZOS); n, m = im.size; a = np.asarray(im, np.float64); yy, xx = np.mgrid[0:m, 0:n]
    weave = np.sin(xx * math.pi * 2 / 2.7) * np.cos(yy * math.pi * 2 / 2.7) + 0.6 * nd.gaussian_filter(r.normal(size=(m, n)), (0.4, 2.5)) * 2 + 0.6 * nd.gaussian_filter(r.normal(size=(m, n)), (2.5, 0.4)) * 2
    slow = nd.gaussian_filter(r.normal(size=(m, n)), 40); slow /= slow.std(); a *= (1 + 0.022 * weave + 0.02 * slow)[..., None]
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(HERE / "color.jpg", quality=93)
    gx = (np.roll(weave, -1, 1) - np.roll(weave, 1, 1)) * 0.10; gy = (np.roll(weave, -1, 0) - np.roll(weave, 1, 0)) * 0.10; N = np.stack([-gx, gy, np.ones_like(gx)], -1); N /= np.linalg.norm(N, axis=2, keepdims=True); Image.fromarray(((N * 0.5 + 0.5) * 255 + 0.5).astype(np.uint8)).save(HERE / "normal.jpg", quality=92)
    (HERE / "material.json").write_text(json.dumps({"id": "book-covers", "source": "drawn by make.py, original designs with invented titles", "license": "made for this project", "size_m": [W, H], "roughness": 0.62, "normal_strength": 0.5, "files": {"color": "color.jpg", "normal": "normal.jpg"}}, indent=2) + "\n")
    out = HERE.parent / "paper-pages"; out.mkdir(exist_ok=True); lines = r.normal(size=512); lines = (lines - nd.gaussian_filter1d(lines, 6, mode="wrap")) * 0.035 + (r.random(512) < 0.05) * -0.10 + nd.gaussian_filter1d(r.normal(size=512), 14, mode="wrap") * 0.12
    p = np.repeat(lines[:, None], 512, 1) + nd.gaussian_filter(r.normal(size=(512, 512)), (0.5, 9), mode="wrap") * 0.09; Image.fromarray(np.clip((1 + p)[..., None] * np.array([226, 217, 198]), 0, 255).astype(np.uint8)).save(out / "color.jpg", quality=92)
    (out / "material.json").write_text(json.dumps({"id": "paper-pages", "source": "drawn by materials/book-covers/make.py", "license": "made for this project", "size_m": [0.06, 0.06], "roughness": 0.85, "files": {"color": "color.jpg"}}, indent=2) + "\n")


if __name__ == "__main__": draw()
