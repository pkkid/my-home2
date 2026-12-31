"""Draws three board game boxes, original designs with invented titles. One picture holds them at real scale: each area is the lid with its four sides folded out.
`BOXES` is also read by the asset.

    uv run -q --with pillow --with numpy --with scipy materials/print-game-boxes/make.py"""
import json, math, pathlib, subprocess
HERE = pathlib.Path(__file__).resolve().parent
#       width, depth, height of the box, left and top of its area, in meters. The area is (w + 2h) x (d + 2h), the front side is below the lid
BOXES = {"tides": (0.296, 0.296, 0.070, 0.004, 0.004), "grove": (0.270, 0.190, 0.052, 0.446, 0.004), "comet": (0.240, 0.160, 0.044, 0.446, 0.304)}
W, H = 0.828, 0.560


def draw():
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
    from scipy.ndimage import gaussian_filter
    S = 3000; im = Image.new("RGB", (round(W * S), round(H * S)), "#777"); r = np.random.default_rng(7); K = 1000
    def font(n, mm): return ImageFont.truetype(subprocess.run(["fc-match", "-f", "%{file}", n], capture_output=True, text=True).stdout, round(mm * S / 1000))
    def text(d, s, f, x, y, color, track=0.0, scale=S / 1000):
        ws = [f.getlength(c) + track * scale for c in s]; X = x * scale - (sum(ws) - track * scale) / 2
        for c, w in zip(s, ws): d.text((X, y * scale), c, font=f, fill=color, anchor="lm"); X += w
    def canvas(w, h, bg): m = Image.new("RGB", (round(w * S / 1000), round(h * S / 1000)), bg); return m, ImageDraw.Draw(m), S / 1000
    def grad(m, a, b):
        c = [np.array([int(q[i:i + 2], 16) for i in (1, 3, 5)], float) for q in (a, b)]; t = np.linspace(0, 1, m.size[1])[:, None, None]; m.paste(Image.fromarray(np.broadcast_to(c[0] + (c[1] - c[0]) * t, (m.size[1], m.size[0], 3)).astype(np.uint8)))

    def tides(w, h, full):                                      # a lighthouse on layered waves
        m, d, q = canvas(w, h, "#e9b872"); grad(m, "#1f4f63", "#f0b46a"); d = ImageDraw.Draw(m); base = h * .62 if full else h * .35
        if full:
            cx, cy = w * .64, h * .47; d.ellipse([(cx - 62) * q, (cy - 62) * q, (cx + 62) * q, (cy + 62) * q], fill="#f7dca4"); X = w * .33
            d.polygon([(x * q, y * q) for x, y in ((X - 15, 205), (X - 10, 112), (X + 10, 112), (X + 15, 205))], fill="#f4ead8")
            for y0, y1 in ((128, 146), (165, 184)): a, b = 10 + (y0 - 112) / 93 * 5, 10 + (y1 - 112) / 93 * 5; d.polygon([(x * q, y * q) for x, y in ((X - b, y1), (X - a, y0), (X + a, y0), (X + b, y1))], fill="#b8452f")
            d.rectangle([(X - 13) * q, 107 * q, (X + 13) * q, 112 * q], fill="#22333b"); d.rectangle([(X - 7) * q, 94 * q, (X + 7) * q, 107 * q], fill="#fbe7a8"); d.polygon([((X - 10) * q, 94 * q), (X * q, 83 * q), ((X + 10) * q, 94 * q)], fill="#b8452f"); d.polygon([(x * q, y * q) for x, y in ((X - 60, 215), (X - 22, 198), (X + 24, 200), (X + 58, 215))], fill="#22333b")
        for i, c in enumerate(("#3f8290", "#2f6c7e", "#23566a", "#183f52", "#102c3d")):
            y0 = base + i * (h - base) / 5.2; x = np.linspace(0, w, 500); y = y0 + 5.5 * np.abs(np.sin(x / 19 + i * 1.3)) ** .7 * -1 + 2 * np.sin(x / 47 + i); d.polygon([(a * q, b * q) for a, b in zip(x, y)] + [(w * q, h * q), (0, h * q)], fill=c); d.line([(a * q, b * q) for a, b in zip(x, y)], fill="#cfe3df", width=round(.9 * q))
        if full: text(d, "TIDEKEEPERS", font("Montserrat:bold", 27), w / 2, 38, "#fbf2df", 2.2); text(d, "a game of light and water", font("Montserrat:medium", 9), w / 2, 62, "#fbe3b8", .8); text(d, "2 to 4 players", font("Montserrat:medium", 7.5), w / 2, h - 14, "#dcebe6", .6)
        else: text(d, "TIDEKEEPERS", font("Montserrat:bold", 20), w / 2, h * .42, "#fbf2df", 2.0)
        return m

    def grove(w, h, full):                                      # rows of trees in quiet greens
        m, d, q = canvas(w, h, "#2f4a3a"); g = np.random.default_rng(3); C = ("#7f9b63", "#c7a452", "#5c7d5a", "#a9b98a", "#d98a4a"); s = 21
        for j in range(-1, int(h / (s * .78)) + 2):
            for i in range(-1, int(w / s) + 2):
                x, y = (i + .5 * (j % 2)) * s, j * s * .78; c = C[g.integers(5)]; k = g.integers(3)
                d.rectangle([(x - .9) * q, y * q, (x + .9) * q, (y + 13) * q], fill="#1f3228")
                if k == 0: d.ellipse([(x - 7) * q, (y - 8) * q, (x + 7) * q, (y + 7) * q], fill=c)
                elif k == 1: [d.polygon([((x - 7 + t) * q, (y + 7 - 5 * t) * q), (x * q, (y - 4 - 3.4 * t) * q), ((x + 7 - t) * q, (y + 7 - 5 * t) * q)], fill=c) for t in (0, 1, 2)]
                else: d.ellipse([(x - 5) * q, (y - 10) * q, (x + 5) * q, (y + 8) * q], fill=c)
        a = (w * .17, h * .32, w * .83, h * .68) if full else (w * .15, h * .16, w * .85, h * .84); d.rounded_rectangle([v * q for v in a], radius=4 * q, fill="#f2ead6", outline="#c7a452", width=round(1.2 * q)); text(d, "Hollow Grove", font("Libertinus Serif Display", 25 if full else 17), w / 2, h * (.475 if full else .5), "#2f4a3a", .5)
        if full: text(d, "PLANT, GROW, GATHER", font("Montserrat:medium", 6.5), w / 2, h * .60, "#8a6b2c", 1.2)
        return m

    def comet(w, h, full):                                      # rings and dots on deep blue
        m, d, q = canvas(w, h, "#1c2340"); g = np.random.default_rng(9)
        for _ in range(int(w * h / 90)): x, y, s = g.uniform(0, w), g.uniform(0, h), g.uniform(.15, .5); d.ellipse([(x - s) * q, (y - s) * q, (x + s) * q, (y + s) * q], fill="#cfd6ee")
        cx, cy = w * .5, h * (1.02 if full else 2.75)
        for i, c in enumerate(("#e0654a", "#eba14b", "#f0d58a", "#6fb0ae", "#3f6f9c")): R = (112 - i * 17) * (1 if full else .9); d.arc([(cx - R) * q, (cy - R) * q, (cx + R) * q, (cy + R) * q], 180, 360, fill=c, width=round(5 * q)); a = math.radians(205 + i * 27); x, y = cx + (R - 2.5) * math.cos(a), cy + (R - 2.5) * math.sin(a); d.ellipse([(x - 6) * q, (y - 6) * q, (x + 6) * q, (y + 6) * q], fill="#fbf4e2")
        text(d, "SLOW COMET", font("Montserrat:bold", 17 if full else 15), w / 2, h * (.17 if full else .34), "#fbf4e2", 3.0); return m
    for name, fn in (("tides", tides), ("grove", grove), ("comet", comet)):
        w, d_, h, x, y = (v * K for v in BOXES[name]); u = lambda v: round(v * S / K); im.paste(fn(w, d_, True), (u(x + h), u(y + h))); f = fn(w, h, False); s = fn(d_, h, False)
        im.paste(f, (u(x + h), u(y + h + d_))); im.paste(f.rotate(180), (u(x + h), u(y))); im.paste(s.rotate(90, expand=True), (u(x + h + w), u(y + h))); im.paste(s.rotate(-90, expand=True), (u(x), u(y + h)))
    a = np.asarray(im, float); fine = r.normal(size=a.shape[:2]); im = Image.fromarray(np.clip(a * .93 + 6 + fine[..., None] * 1.6, 0, 255).astype(np.uint8)); im.save(HERE / "color.jpg", quality=92)
    n = gaussian_filter(r.normal(size=(1024, 1024)), 1.3, mode="wrap")
    (HERE / "material.json").write_text(json.dumps({"id": "print-game-boxes", "source": "drawn by materials/print-game-boxes/make.py, original designs with invented titles", "license": "made for this project", "color": "#ffffff", "size_m": [W, H], "roughness": .42, "files": {"color": "color.jpg"}}, indent=2) + "\n")


if __name__ == "__main__": draw()
