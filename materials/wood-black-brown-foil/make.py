#!/usr/bin/env python3
"""Draws the materials made for the family room. Every picture is original work, except the small prints, which are cropped from the CC0 landscapes in media/tv-slides.

    uv run -q --with pillow --with numpy --with scipy materials/wood-black-brown-foil/make.py [material-id ...]
"""
import json, math, pathlib, subprocess, sys
import numpy as np
try: from PIL import Image, ImageDraw, ImageFont; from scipy import ndimage as nd
except ImportError: pass                                       # Blender reads only the numbers in this file
ROOT = pathlib.Path(__file__).resolve().parents[1]; ME = "drawn by materials/wood-black-brown-foil/make.py"

rgb = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float)
def noise(r, shape, sigma): a = nd.gaussian_filter(r.normal(size=shape), sigma, mode="wrap"); return a / a.std()
def save(mid, name, a, q=93): (ROOT / mid).mkdir(exist_ok=True); Image.fromarray(np.clip(a + 0.5, 0, 255).astype(np.uint8)).save(ROOT / mid / name, quality=q, subsampling=0)
def normal(mid, h, k):
    """h: height in pixels, k: strength. Wraps around."""
    gx, gy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k / 2, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k / 2; n = np.stack([-gx, gy, np.ones_like(gx)], -1); save(mid, "normal.jpg", (n / np.linalg.norm(n, axis=2, keepdims=True) * 0.5 + 0.5) * 255, 92)
def spec(mid, size, files, **kw):
    d = {"id": mid, "source": ME, "license": "made for this project", "size_m": size, **kw, "files": {f: f + ".jpg" for f in files}}; (ROOT / mid / "material.json").write_text(json.dumps(d, indent=2) + "\n"); print(mid)


def foil():
    """Printed black-brown wood foil: straight, quiet grain with fine pores."""
    m, r, n = "wood-black-brown-foil", np.random.default_rng(4), 1024; warp = noise(r, (n, n), (60, 220)) * 7
    g = noise(r, (n, n), (1.6, 150)) * 0.45 + noise(r, (n, n), (7, 260)) * 0.7; yy, xx = np.mgrid[0:n, 0:n]; g = nd.map_coordinates(g, [(yy + warp) % n, xx], order=1, mode="wrap"); g /= g.std()
    p = noise(r, (n, n), (0.55, 13)); pores = np.clip(p - 1.5, 0, 1.5) / 1.5
    c = rgb("#26221f") * (1 + 0.030 * g[..., None] - 0.22 * pores[..., None]) + np.array([1.4, 0.5, 0.0]) * noise(r, (n, n), (30, 200))[..., None] * 0.6
    save(m, "color.jpg", c); normal(m, g * 0.10 - pores * 0.9, 0.55); save(m, "roughness.jpg", 128 + 9 * g + 45 * pores + 8 * noise(r, (n, n), 50)); spec(m, [0.8, 0.8], ["color", "normal", "roughness"], roughness=0.42, roughness_range=[0.28, 0.58], normal_strength=0.5)


PALETTE = {k: (i, c) for i, (k, c) in enumerate({
    "black": "#1a1a1c", "dark-gray": "#54585c", "gray": "#969b9f", "white": "#e9e7e0", "red": "#b01d1a", "dark-red": "#64141a", "blue": "#1b52a0", "navy": "#1a2946",
    "azure": "#3a93cb", "light-blue": "#9bbfd8", "yellow": "#eeb21a", "orange": "#d96516", "tan": "#d5be8c", "dark-tan": "#94805b", "brown": "#50301e", "rust": "#7b3d22",
    "green": "#2a853b", "dark-green": "#1d4630", "lime": "#a0bf28", "sand-green": "#7b9b84", "pink": "#e19bae", "purple": "#583987", "lavender": "#af9acb", "gold": "#ab853a",
    "silver": "#b0b3b5", "skin": "#e6b18a", "skin-dark": "#c38560", "cream": "#ece0c3", "teal": "#1a797d", "coral": "#dc6455", "mint": "#a5d0bc", "warm-gray": "#87817a",
    "ink": "#22242a", "bone": "#dcd3bd", "olive": "#6d7034", "sky": "#6fb3dd", "steel": "#8d9398", "moss": "#56703a", "wine": "#4a1f2c", "sand": "#c9b28a"}.items())}
CELLS, CELL = 8, 0.08                                                    # 8 x 8 fields, 80 mm each


def palettes():
    a = np.full((512, 512, 3), 128.0)
    for i, c in PALETTE.values(): y, x = divmod(i, CELLS); a[y * 64:(y + 1) * 64, x * 64:(x + 1) * 64] = rgb(c)
    r = np.random.default_rng(1); f = noise(r, (512, 512), 9)
    for m, lo, hi in (("plastic-toy-brick", 0.13, 0.24), ("paint-small-parts", 0.32, 0.50), ("glaze-figurine", 0.06, 0.16)):
        save(m, "color.jpg", a, 96); save(m, "roughness.jpg", 128 + 45 * f); spec(m, [CELLS * CELL] * 2, ["color", "roughness"], roughness=(lo + hi) / 2, roughness_range=[lo, hi], note="A field of plain colors, 80 mm each. PALETTE in make.py lists them")


def pegboard():
    """White hardboard with a 6.5 mm hole every 25.4 mm. One hole per tile, in the middle."""
    m, n = "pegboard-white-holes", 256; yy, xx = np.mgrid[0:n, 0:n]; d = np.hypot(xx - n / 2 + 0.5, yy - n / 2 + 0.5) * 25.4 / n; hole = np.clip((3.25 - d) / 0.12 + 0.5, 0, 1); lip = np.exp(-((d - 3.35) / 0.22) ** 2)
    r = np.random.default_rng(3); wall = np.clip((yy - n / 2) / (3.25 / 25.4 * n), -1, 1) * 0.5 + 0.5; inside = rgb("#1d1b19") * (1 - 0.0) + (rgb("#6b5137") - rgb("#1d1b19")) * (np.clip((d - 2.5) / 0.75, 0, 1) * np.clip(wall * 1.6 - 0.6, 0, 1))[..., None]
    c = rgb("#e9e8e3") * (1 - 0.05 * lip[..., None]) * (1 + 0.004 * noise(r, (n, n), 3)[..., None]); save(m, "color.jpg", c * (1 - hole[..., None]) + inside * hole[..., None]); h = -np.clip((3.6 - d) / 0.4, 0, 1) * 6 * (1 - hole); normal(m, h + noise(r, (n, n), 2) * 0.10, 0.5); spec(m, [0.0254, 0.0254], ["color", "normal"], roughness=0.34, normal_strength=0.8)


def smoke():
    """Fronts of clear plastic drawers over a dark inside: a milky gray with soft upright streaks. The see-through part is painted, so 96 drawers cost no blending."""
    m, r, n = "plastic-drawer-smoke", np.random.default_rng(31), 512; s = noise(r, (n, n), (90, 5)) * 0.5 + noise(r, (n, n), (40, 26)) * 0.8 + noise(r, (n, n), 60) * 0.6; save(m, "color.jpg", rgb("#5b6063") * (1 + 0.13 * s[..., None])); f = noise(r, (n, n), 7); save(m, "roughness.jpg", 128 + 40 * f)
    spec(m, [0.4, 0.4], ["color", "roughness"], roughness=0.18, roughness_range=[0.10, 0.28])


def mesh():
    """Woven chair mesh: black threads with small dark holes."""
    m, n = "fabric-mesh-black", 256; yy, xx = np.mgrid[0:n, 0:n]; k = 8; u, v = xx / n * k, yy / n * k; v2 = v + 0.5 * (np.floor(u) % 2); a = np.abs((u % 1) - 0.5), np.abs((v2 % 1) - 0.5); d = np.hypot(a[0] * 1.15, a[1] * 0.86); hole = np.clip((0.30 - d) / 0.05 + 0.5, 0, 1); r = np.random.default_rng(6)
    t = 1 + 0.16 * np.sin(u * 2 * math.pi * 3) * np.cos(v2 * 2 * math.pi * 3) + 0.05 * noise(r, (n, n), 1); save(m, "color.jpg", (rgb("#262628") * t[..., None]) * (1 - hole[..., None]) + rgb("#0b0b0c") * hole[..., None]); normal(m, nd.gaussian_filter(-hole * 5, 1.5, mode="wrap"), 0.5); spec(m, [0.024, 0.024], ["color", "normal"], roughness=0.82, normal_strength=0.8)


def curtain():
    """Blue-gray satin weave with thin pale strands and small dots, like drifting seeds."""
    m, n, L = "fabric-satin-dusty-blue", 2048, 0.6; r = np.random.default_rng(12); s = 2; im = Image.new("L", (n, n), 0); d = ImageDraw.Draw(im)
    def line(pts, w, v):
        for ox in (-n, 0, n):
            for oy in (-n, 0, n): d.line([(x + ox, y + oy) for x, y in pts], fill=v, width=w, joint="curve")
    def dot(x, y, q, v):
        for ox in (-n, 0, n):
            for oy in (-n, 0, n): d.ellipse([x + ox - q, y + oy - q, x + ox + q, y + oy + q], fill=v)
    spots = []
    while len(spots) < 30:
        x, y = r.uniform(0, n, 2)
        if all(np.hypot(min(abs(x - a), n - abs(x - a)), min(abs(y - b), n - abs(y - b))) > 235 for a, b in spots): spots.append((x, y))
    for x, y in spots:                                             # one long bent stem with a small star of threads at its end
        a = r.uniform(0, 7); bend = r.uniform(-1.4, 1.4); ln = r.uniform(130, 330); pts = []
        px, py = x, y
        for i in range(24): q = a + bend * i / 23; pts.append((px, py)); px += math.cos(q) * ln / 23; py += math.sin(q) * ln / 23
        line(pts, 3, int(r.uniform(95, 150)))
        for k in range(int(r.integers(6, 10))): b = a + math.pi + r.uniform(-1.25, 1.25); q = r.uniform(22, 48); line([(x, y), (x + math.cos(b) * q, y + math.sin(b) * q)], 2, int(r.uniform(120, 190))); dot(x + math.cos(b) * q, y + math.sin(b) * q, 3.2, 215)
        dot(x, y, 5, 230)
    for _ in range(70): dot(*r.uniform(0, n, 2), r.uniform(2, 4.5), int(r.uniform(120, 215)))
    p = nd.gaussian_filter(np.asarray(im, float) / 255, 0.8, mode="wrap")[..., None]; yy, xx = np.mgrid[0:n, 0:n]
    w = np.sin(xx * math.pi * 2 / 4) * 0.5 * np.cos((yy + (xx // 4 % 2) * 4) * math.pi * 2 / 8) + 0.5 * noise(r, (n, n), (0.6, 5)) * 0.5 + 0.5 * noise(r, (n, n), (6, 0.6)) * 0.5
    c = rgb("#70829b") * (1 + 0.040 * w[..., None] + 0.012 * noise(r, (n, n), 60)[..., None]); c = c * (1 - p * 0.75) + rgb("#ccd6e0") * p * 0.75; save(m, "color.jpg", c, 91); normal(m, w * 0.5, 0.5); spec(m, [L, L], ["color", "normal"], roughness=0.62, normal_strength=0.45, sheen=0.18, sheen_color="#d5dfeb", sheen_roughness=0.45, translucency=0.08)


def rug():
    """The small rug at the sliding door: blocks in blue, navy, cream, and taupe with rings across them. An original drawing in the same style."""
    m, S = "rug-blue-circles", 4; W, H = 0.95, 0.50; w, h = 1536, 808; k = w / W * S / S; im = Image.new("RGB", (w * 2, h * 2)); d = ImageDraw.Draw(im); q = w * 2 / W
    cream, taupe, blue, navy, white = "#d5d2cc", "#776c6e", "#2e4e7e", "#1d2e50", "#e3e2de"
    def rect(x0, y0, x1, y1, c): d.rectangle([x0 * q, y0 * q, x1 * q, y1 * q], fill=c)
    def ring(x, y, R, t, c, a=0, b=360): d.arc([(x - R) * q, (y - R) * q, (x + R) * q, (y + R) * q], a, b, fill=c, width=max(1, round(t * q)))
    rect(0, 0, W, H, cream); rect(0.00, 0.00, 0.235, 0.17, navy); rect(0.235, 0.12, 0.47, 0.35, taupe); rect(0.13, 0.17, 0.235, 0.40, blue); rect(0.47, 0.00, 0.66, 0.12, blue); rect(0.60, 0.23, 0.95, 0.50, blue); rect(0.60, 0.33, 0.76, 0.50, taupe); rect(0.80, 0.00, 0.95, 0.13, taupe); rect(0.00, 0.40, 0.18, 0.50, taupe); rect(0.37, 0.35, 0.47, 0.50, navy)
    d.ellipse([(0.735 - 0.115) * q, (0.225 - 0.115) * q, (0.735 + 0.115) * q, (0.225 + 0.115) * q], fill=blue)
    for x in (0.690, 0.722, 0.754): b = math.sqrt(0.094 ** 2 - (x + 0.006 - 0.735) ** 2); rect(x, 0.225 - b, x + 0.013, 0.225 + b, white)      # bars inside the large ring, as on the real one
    ring(0.735, 0.225, 0.150, 0.020, white); ring(0.735, 0.225, 0.122, 0.018, navy); ring(0.735, 0.225, 0.098, 0.010, white)
    ring(0.170, 0.255, 0.128, 0.013, navy); ring(0.170, 0.255, 0.108, 0.006, white); ring(0.500, 0.070, 0.080, 0.013, navy); ring(0.500, 0.070, 0.060, 0.010, taupe); ring(0.430, 0.400, 0.115, 0.013, white); ring(0.430, 0.400, 0.092, 0.007, taupe); ring(0.045, 0.045, 0.085, 0.012, white); ring(0.905, 0.455, 0.075, 0.012, navy); ring(0.905, 0.455, 0.055, 0.008, white)
    a = np.asarray(im.resize((w, h), Image.LANCZOS), float); r = np.random.default_rng(9)
    jag = [noise(r, (h, w), 1.1) * 0.9 for _ in range(2)]; yy, xx = np.mgrid[0:h, 0:w]; a = np.stack([nd.map_coordinates(a[..., i], [np.clip(yy + jag[0], 0, h - 1), np.clip(xx + jag[1], 0, w - 1)], order=1) for i in range(3)], -1)
    tuft = noise(r, (h, w), 1.0); lay = noise(r, (h, w), (14, 40)); a *= (1 + 0.085 * tuft + 0.045 * lay)[..., None]; edge = np.abs(np.gradient(nd.gaussian_filter(a.mean(2), 1.5))[0]) + np.abs(np.gradient(nd.gaussian_filter(a.mean(2), 1.5))[1])
    save(m, "color.jpg", a, 92); normal(m, nd.gaussian_filter(tuft, 0.6) * 1.6 + lay * 1.2 - np.clip(edge, 0, 12) * 0.25, 0.55); spec(m, [W, H], ["color", "normal"], roughness=0.95, normal_strength=0.8, sheen=0.25, sheen_color="#dfe3ea", sheen_roughness=0.5)


def cottons():
    """Two small craft cottons: blue with dots, green with sprigs."""
    for m, base, ink, kind in (("fabric-cotton-blue-dot", "#44688f", "#e8e6de", 0), ("fabric-cotton-green-sprig", "#6f8f68", "#e4e6d2", 1)):
        n, L, r = 768, 0.12, np.random.default_rng(kind + 20); im = Image.new("L", (n, n), 0); d = ImageDraw.Draw(im); g = n // 6
        for i in range(-1, 8):
            for j in range(-1, 8):
                x, y = i * g + (j % 2) * g / 2, j * g
                if not kind: d.ellipse([x - 13, y - 13, x + 13, y + 13], fill=255)
                else:
                    f = 1 if (j // 1) % 2 else -1; d.line([(x, y + 34), (x + 6 * f, y), (x, y - 30)], fill=255, width=4, joint="curve")
                    for t in (-22, -6, 10): d.ellipse([x + 4 * f, y + t - 8, x + 26 * f, y + t + 4] if f > 0 else [x + 26 * f, y + t - 8, x + 4 * f, y + t + 4], fill=255); d.ellipse([x - 22 if f > 0 else x, y + t - 2, x if f > 0 else x + 22, y + t + 9], fill=255)
        p = nd.gaussian_filter(np.asarray(im, float) / 255, 0.9, mode="wrap")[..., None]; yy, xx = np.mgrid[0:n, 0:n]; w = np.sin(xx * math.pi * 2 / 3) * np.sin(yy * math.pi * 2 / 3) + 0.4 * noise(r, (n, n), (0.5, 4)) + 0.4 * noise(r, (n, n), (4, 0.5)); c = rgb(base) * (1 - p) + rgb(ink) * p
        save(m, "color.jpg", c * (1 + 0.035 * w[..., None])); normal(m, w * 0.35, 0.5); spec(m, [L, L], ["color", "normal"], roughness=0.9, normal_strength=0.5)


# ---- small prints for frames: id -> (slide, center of the crop, share of the picture's height, width and height in meters, left and top in the sheet)
PRINTS = {"square": ("05", 0.30, 0.90, 0.240, 0.240, 0.005, 0.005), "white": ("12", 0.55, 0.95, 0.200, 0.150, 0.255, 0.005), "small": ("02", 0.72, 0.95, 0.090, 0.135, 0.465, 0.005), "bright": ("07", 0.55, 0.9, 0.140, 0.092, 0.255, 0.165), "top": ("11", 0.35, 0.95, 0.180, 0.130, 0.405, 0.165)}
SHEET = (0.60, 0.30)


def prints():
    m, k = "print-small-landscapes", 2560; W, H = SHEET; out = Image.new("RGB", (round(W * k), round(H * k)), "#d8d6cf")
    for s, cx, part, w, h, x, y in PRINTS.values():
        im = Image.open(ROOT.parent / f"media/tv-slides/landscape-{s}.jpg").convert("RGB"); ch = im.height * part; cw = ch * w / h
        if cw > im.width: cw = im.width; ch = cw * h / w
        l = min(max(cx * im.width - cw / 2, 0), im.width - cw); t = (im.height - ch) / 2; g = 0.003; tile = im.resize((round((w + 2 * g) * k), round((h + 2 * g) * k)), Image.LANCZOS, box=(l, t, l + cw, t + ch)); out.paste(tile, (round((x - g) * k), round((y - g) * k)))
    a = np.asarray(out, float); a = 16 + a * 0.86; save(m, "color.jpg", a, 92); d = {"id": m, "source": "cropped from media/tv-slides (Poly Haven panoramas: sunflowers, cape_hill, secluded_beach, kiara_8_sunset, simons_town_rocks) by materials/wood-black-brown-foil/make.py", "license": "CC0-1.0", "size_m": [W, H], "roughness": 0.35, "files": {"color": "color.jpg"}}; (ROOT / m / "material.json").write_text(json.dumps(d, indent=2) + "\n"); print(m)


ALL = {"wood-black-brown-foil": foil, "plastic-toy-brick": palettes, "pegboard-white-holes": pegboard, "fabric-mesh-black": mesh, "plastic-drawer-smoke": smoke, "fabric-satin-dusty-blue": curtain, "rug-blue-circles": rug, "fabric-cotton-blue-dot": cottons, "print-small-landscapes": prints}
if __name__ == "__main__":
    for k in sys.argv[1:] or ALL: ALL[k]()
