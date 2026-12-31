#!/usr/bin/env -S uv run -q --with pillow --with numpy --with scipy
"""Draws the materials of the garage: enamels, brushed dark steel, bamboo top, pale pine, cloth, dart board face, clock dial, tire tread, and padding.
Run it from anywhere. Give names to make only those."""
import hashlib, json, math, pathlib, sys, tempfile, urllib.request
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter, map_coordinates

HERE = pathlib.Path(__file__).resolve(); ROOT = HERE.parents[2]; ME = "made for this project (materials/enamel-black-cabinet/make.py)"
CACHE = pathlib.Path(tempfile.gettempdir()) / "garage-materials"; CACHE.mkdir(exist_ok=True)
lin = lambda c: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
enc = lambda c: np.where(c <= 0.0031308, c * 12.92, 1.055 * np.clip(c, 0, None) ** (1 / 2.4) - 0.055)
rgb = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32)


def raw(asset, kind):
    """A free (CC0) texture from Poly Haven, kept in a temporary folder."""
    f = CACHE / f"{asset}-{kind}.jpg"
    if not f.exists():
        get = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "asset-fetch/1.0"}), timeout=120).read()
        e = json.loads(get(f"https://api.polyhaven.com/files/{asset}"))[kind]["2k"]["jpg"]; d = get(e["url"]); assert hashlib.md5(d).hexdigest() == e["md5"]; f.write_bytes(d)
    return np.asarray(Image.open(f).convert("RGB"), np.float32) / 255


def noise(n, sigma, seed, m=None):
    """Soft noise that repeats without a seam, about -1 to 1. sigma: one number or (down, across)."""
    a = gaussian_filter(np.random.default_rng(seed).standard_normal((n, m or n)), sigma, mode="wrap"); return (a / a.std()).astype(np.float32)


def normal(h, px):
    """Normal map (OpenGL) of heights in meters, px: size of a pixel in meters."""
    dx, dy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2 / px, (np.roll(h, 1, 0) - np.roll(h, -1, 0)) / 2 / px
    v = np.stack([-dx, -dy, np.ones_like(h)], -1); return v / np.linalg.norm(v, axis=-1, keepdims=True) * 0.5 + 0.5


def save(mid, spec, **maps):
    out = ROOT / "materials" / mid; out.mkdir(exist_ok=True); files = {}
    for k, a in maps.items():
        im = a if isinstance(a, Image.Image) else Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)); im.save(out / f"{k}.jpg", quality=93, subsampling=0); files[k] = f"{k}.jpg"
    (out / "material.json").write_text(json.dumps({"id": mid, "source": ME, "license": "made for this project", **spec, "files": files}, indent=2) + "\n"); print(mid)


def tint(a, to, contrast=1.0, keep=0.25):
    """New average color. contrast: how much of the light and dark stays. keep: how much of the color differences."""
    a = np.log(lin(a) + 0.004); g = a.mean(-1, keepdims=True); d = (g - g.mean()) + keep * ((a - g) - (a - g).mean((0, 1))); return enc(np.exp(d * contrast) / np.exp(d * contrast).mean((0, 1)) * lin(rgb(to)))


# ---------------------------------------------------------------- enamels and plastics

def enamel_black_cabinet():
    n, s = 1024, 0.30; h = noise(n, 8, 1) * 0.5e-6 + noise(n, 30, 2) * 2.2e-6
    save("enamel-black-cabinet", dict(about="Smooth glossy black powder coat of garage cabinets, with a very fine orange peel", color="#0c0c0d", roughness=0.17, roughness_range=[0.14, 0.21], normal_strength=1.0, size_m=[s, s], texels_per_m=n / s, screen_reflections=True), normal=normal(h, s / n), roughness=0.5 + 0.16 * noise(n, 60, 3) + 0.06 * noise(n, 5, 4))


def enamel_black_pebble():
    n, s = 1024, 0.12; h = noise(n, 6, 11); h = np.tanh(h * 1.1) * 1.5e-5
    save("enamel-black-pebble", dict(about="Pebbled black paint of an older refrigerator", color="#0b0b0c", roughness=0.24, roughness_range=[0.19, 0.31], normal_strength=0.8, size_m=[s, s], texels_per_m=n / s), normal=normal(h, s / n), roughness=0.5 + 0.18 * noise(n, 40, 12))


def steel_brushed_dark():
    n, s = 1024, 0.40; line = noise(n, (90, 0.7), 21) + 0.6 * noise(n, (240, 1.5), 22)          # grain runs down
    save("steel-brushed-dark", dict(about="Dark stainless steel, grain along v on upright faces", metallic=1.0, roughness=0.27, roughness_range=[0.21, 0.34], normal_strength=0.5, size_m=[s, s], texels_per_m=n / s), color=enc(lin(rgb("#7f8082")) * np.clip(1 + 0.022 * line, 0.6, 1.5)[..., None]), normal=normal(line * 4e-7, s / n), roughness=0.5 + 0.13 * line)


def metal_aluminum_extruded():
    n, s = 512, 0.12; line = noise(n, (200, 0.8), 25) + 0.5 * noise(n, (300, 4), 26)
    save("metal-aluminum-extruded", dict(about="Bright extruded aluminum, faint draw lines along v on upright faces", metallic=1.0, roughness=0.24, roughness_range=[0.19, 0.3], normal_strength=0.4, size_m=[s, s], texels_per_m=n / s), color=enc(lin(rgb("#c9cbcd")) * np.clip(1 + 0.02 * line, 0.8, 1.2)[..., None]), normal=normal(line * 2.5e-7, s / n), roughness=0.5 + 0.13 * line)


def plastics():
    n, s = 512, 0.08; h = np.tanh(noise(n, 2.2, 31)) * 4e-6; r = 0.5 + 0.03 * noise(n, 26, 32) + 0.07 * noise(n, 2, 33); nm = normal(h, s / n)
    for mid, c, lo, hi, about in (("plastic-orange", "#d8561a", 0.34, 0.48, "Orange tool housing with a fine molded texture"), ("plastic-graphite", "#3b3e41", 0.36, 0.52, "Dark gray tool housing with a fine molded texture"), ("plastic-green-tool", "#4f8f2a", 0.32, 0.46, "Green tool grip with a fine molded texture"), ("plastic-gray-tool", "#83878a", 0.36, 0.52, "Mid gray tool housing with a fine molded texture"), ("plastic-yellow-pale", "#ead65a", 0.34, 0.46, "Pale yellow plastic of a ruler or a tool part")):
        save(mid, dict(about=about, color=c, roughness=(lo + hi) / 2, roughness_range=[lo, hi], normal_strength=0.7, size_m=[s, s], texels_per_m=n / s), normal=nm, roughness=r)


def paint_bike_olive():
    n, s = 512, 0.10; f = noise(n, 0.8, 41)
    save("paint-bike-olive", dict(about="Satin gunmetal olive paint of a bicycle frame with a trace of metal flake", metallic=0.55, roughness=0.32, roughness_range=[0.27, 0.38], size_m=[s, s], texels_per_m=n / s), color=enc(lin(rgb("#54534c")) * np.clip(1 + 0.10 * f, 0.5, 1.6)[..., None]), roughness=0.5 + 0.1 * noise(n, 30, 42))


def metal_table_gray():
    n, s = 1024, 0.25; g = noise(n, (0.8, 60), 51)
    save("metal-table-gray", dict(about="Gray coated cast aluminum of a saw table, finely machined along u", metallic=0.55, roughness=0.4, roughness_range=[0.32, 0.5], normal_strength=0.6, size_m=[s, s], texels_per_m=n / s), color=enc(lin(rgb("#86888a")) * np.clip(1 + 0.05 * g + 0.03 * noise(n, 40, 52), 0.6, 1.4)[..., None]), normal=normal(g * 8e-7, s / n), roughness=0.5 + 0.12 * g)


# ---------------------------------------------------------------- wood and cloth

def bamboo_butcher_block():
    """Strips 20 mm wide with their own tone, glued side by side, each with darker knuckles where the culm had a joint."""
    c, r, nm = raw("bamboo_veneer", "Diffuse"), raw("bamboo_veneer", "Rough"), raw("bamboo_veneer", "nor_gl"); n = 2048; s = 1.2; rows = 60; g = np.random.default_rng(61); c = tint(c, "#c99a5c", 1.0, 0.5); yy, xx = np.mgrid[0:n, 0:n].astype(np.float32); out = np.zeros_like(c); rr = np.zeros((n, n), np.float32); nn = np.zeros_like(c); h = np.zeros((n, n), np.float32)
    for k in range(rows):
        a, b = round(k * n / rows), round((k + 1) * n / rows); oy, ox = g.integers(0, n), g.integers(0, n); take = np.arange(oy, oy + b - a) % n; w = np.roll(c[take], ox, 1); rr[a:b] = np.roll(r[take, :, 0], ox, 1); nn[a:b] = np.roll(nm[take], ox, 1)
        cuts = g.uniform(0, 1); x = xx[0] / n; piece = ((x - cuts) % 1.0) < 0.52; tone = np.where(piece, g.normal(1, 0.055), g.normal(1, 0.055)); warm = np.where(piece, g.normal(0, 0.02), g.normal(0, 0.02)); w = enc(lin(w) * tone[None, :, None] * np.stack([1 + warm, np.ones(n), 1 - 1.4 * warm], -1)[None])
        at = g.uniform(0, 0.3)
        while at < 1:                                      # knuckles
            wob = 0.0011 * np.sin(np.linspace(0, math.pi * g.uniform(1, 2.4), b - a) + g.uniform(0, 6)); d = (x[None] - at - wob[:, None]) * s; dark = g.uniform(0.16, 0.36) * np.exp(-(d / 0.0042) ** 2) + 0.10 * np.exp(-((d - 0.010) / 0.012) ** 2); w = enc(lin(w) * (1 - dark[..., None] * np.array([0.75, 1.0, 1.25]))); at += g.uniform(0.17, 0.31)
        out[a:b] = w; h[a] = -2.5e-5; out[a] = enc(lin(out[a]) * 0.86)
        for q in (cuts, cuts + 0.52): j = int((q % 1) * n); out[a:b, j] = enc(lin(out[a:b, j]) * 0.80); h[a:b, j] = -2.5e-5
    nm2 = normal(h, s / n); nn = nn * 0.5 + 0.25 + (nm2 - 0.5) * 1.0; nn[..., 2] = np.maximum(nn[..., 2], 0.8)
    save("bamboo-butcher-block", dict(about="Oiled bamboo work top of 20 mm strips, grain along u", source="https://polyhaven.com/a/bamboo_veneer, cut into strips by materials/enamel-black-cabinet/make.py", license="CC0-1.0", roughness_range=[0.28, 0.5], normal_strength=0.6, size_m=[s, s], texels_per_m=n / s, screen_reflections=True), color=out, normal=nn, roughness=np.clip(0.5 + (rr - rr.mean()) * 2.2, 0, 1))


def wood_pine_pale():
    c = raw("coated_pine", "Diffuse"); r = raw("coated_pine", "Rough")[..., 0]; g = np.log(lin(c).mean(-1) + 0.01); fine = g - gaussian_filter(g, 60, mode="wrap") * 0.75; fine = np.maximum(fine - fine.mean(), -1.5)
    dark = np.clip(-fine / 1.5, 0, 1)[..., None]; light = np.exp(np.clip(fine, None, 0.35) * 0.36)[..., None]; a = lin(rgb("#d3a870")) * light * (1 - dark ** 1.5 * np.array([0.25, 0.45, 0.6]))
    save("wood-pine-pale", dict(about="Pale clear-coated pine with small knots, grain along u", source="https://polyhaven.com/a/coated_pine, bleached by materials/enamel-black-cabinet/make.py", license="CC0-1.0", roughness_range=[0.42, 0.66], normal_strength=0.45, size_m=[0.74, 0.74], texels_per_m=2767), color=enc(a), normal=raw("coated_pine", "nor_gl"), roughness=np.clip(0.5 + (r - r.mean()) * 1.5, 0, 1))


def cloth():
    for mid, src, c, size, about, more in (("fabric-canvas-tan", "rough_linen", "#bf9f78", [0.271, 0.271], "Plain tan cloth stretched over a board", dict(sheen=0.08, sheen_color="#e2cdb0", sheen_roughness=0.5)), ("fabric-shell-navy", "stretch_poplin", "#232a35", [0.291, 0.281], "Dark navy shell of a light jacket", dict(sheen=0.12, sheen_color="#7f8da3", sheen_roughness=0.4))):
        save(mid, dict(about=about, source=f"https://polyhaven.com/a/{src}, dyed by materials/enamel-black-cabinet/make.py", license="CC0-1.0", roughness_range=[0.75, 0.98], normal_strength=0.6, size_m=size, texels_per_m=7000, **more), color=tint(raw(src, "Diffuse"), c, 0.8, 0.1), normal=raw(src, "nor_gl"), roughness=raw(src, "Rough"))


# ---------------------------------------------------------------- prints

ORDER = [20, 1, 18, 4, 13, 6, 10, 15, 2, 17, 3, 19, 7, 16, 8, 11, 14, 9, 12, 5]


def dartboard_bristle():
    """The face of a sisal board, printed 0.451 m wide. The wires and numbers are real wire in the asset."""
    n, s = 2048, 0.451; y, x = np.mgrid[0:n, 0:n]; x = ((x + 0.5) / n - 0.5) * s * 1000; y = (0.5 - (y + 0.5) / n) * s * 1000; w = 0.16; x2, y2 = x + w * noise(n, 4, 71), y + w * noise(n, 4, 72); r = np.hypot(x2, y2); k = (np.floor((np.arctan2(x2, y2) / (2 * math.pi) + 1) * 20 + 0.5) % 20).astype(int); dark = (k % 2 == 0)[..., None]
    BLACK, CREAM, RED, GREEN = (lin(rgb(h)) for h in ("#242220", "#dccca6", "#a92a27", "#1f6a3e")); seg, ring = np.where(dark, BLACK, CREAM), np.where(dark, RED, GREEN); c = seg.copy(); rr = r[..., None]
    c = np.where((rr >= 99) & (rr <= 107) | (rr >= 162) & (rr <= 170), ring, c); c = np.where(rr > 170, BLACK, c); c = np.where(rr <= 15.9, GREEN, c); c = np.where(rr <= 6.35, RED, c)
    spot = np.random.default_rng(73).random((n, n)); spot = gaussian_filter(spot, 0.9, mode="wrap"); spot = (spot - spot.mean()) / spot.std(); tuft = noise(n, 9, 74); f = np.clip(1 + 0.15 * spot + 0.05 * tuft, 0.5, 1.6)[..., None]; c = c * f + 0.006 * np.clip(spot, 0, 3)[..., None]
    save("dartboard-bristle", dict(about="Face of a bristle dart board, the ends of pressed sisal fibers", roughness=0.92, normal_strength=0.8, size_m=[s, s], texels_per_m=n / s), color=enc(c), normal=normal(spot * 3.2e-5 + tuft * 4e-5, s / n / 1))


def clock_dial_arabic():
    n, s = 2048, 0.29; im = Image.new("RGB", (n, n), "#e9e7df"); d = ImageDraw.Draw(im); px = n / s; m = n / 2; ink = "#1a1918"
    font = ImageFont.truetype(str(pathlib.Path.home() / ".fonts/Libertinus/static/OTF/LibertinusSerif-Semibold.otf"), round(0.034 * px))
    for i in range(60):
        a = math.radians(i * 6); big = i % 5 == 0; p = lambda r: (m + r * px * math.sin(a), m - r * px * math.cos(a)); q = p(0.1300); u = (0.0021 if big else 0.0010) * px; d.ellipse((q[0] - u, q[1] - u, q[0] + u, q[1] + u), fill=ink)
    for r, w in ((0.1355, 0.0007), (0.1246, 0.0004)): d.ellipse((m - r * px, m - r * px, m + r * px, m + r * px), outline=ink, width=max(1, round(w * px)))
    for h in range(1, 13): a = math.radians(h * 30); d.text((m + 0.1025 * px * math.sin(a), m - 0.1025 * px * math.cos(a)), str(h), font=font, fill=ink, anchor="mm")
    a = np.asarray(im, np.float32) / 255 * np.clip(1 + 0.006 * noise(n, 1.2, 81), 0.9, 1.1)[..., None]
    save("clock-dial-arabic", dict(about="Printed paper dial, plain serif numbers 1 to 12, no maker's name", roughness=0.62, size_m=[s, s], texels_per_m=px), color=a)


def rubber_tire_tread():
    """Around a hybrid bicycle tire: u runs along the tire (0.055 m), v across it (0.075 m, tread in the middle)."""
    n, m, su, sv = 1024, 1408, 0.055, 0.0756; v, u = np.mgrid[0:m, 0:n].astype(np.float32); u, v = u / n, (v / m - 0.5) * sv; h = np.zeros((m, n), np.float32); a = np.abs(v)
    block = lambda uu, w, cut: (np.abs(((uu % 1) - 0.5)) < w).astype(np.float32) * cut
    h += block(u * 4 + a * 40, 0.40, a < 0.0065) * 0.0009; h += block(u * 4 + 0.5 + a * 60, 0.33, (a > 0.0085) & (a < 0.0135)) * 0.0014; h += block(u * 4 + 0.1 - a * 30, 0.31, (a > 0.0152) & (a < 0.0200)) * 0.0018
    h = gaussian_filter(h, 2.2, mode="wrap"); side = (a > 0.0225).astype(np.float32); h += side * 2e-5 * np.sin(v / 0.0011 * 2 * math.pi) + 6e-6 * np.random.default_rng(91).standard_normal(h.shape); h = gaussian_filter(h, 0.8, mode="wrap")
    save("rubber-tire-tread", dict(about="Black tire tread. Texture runs along the tire in u, v 0 to 1 goes across", roughness=0.8, normal_strength=1.0, size_m=[su, sv], texels_per_m=18600), color=enc(lin(rgb("#1b1b1b")) * np.clip(1 + (h - h.mean()) * 160, 0.72, 1.25)[..., None]), normal=normal(h, su / n))


def foam_hazard_stripe():
    n, s = 1024, 0.40; y, x = np.mgrid[0:n, 0:n] / n; k = ((x + y) * 4) % 1; e = 0.004; t = np.clip((np.abs(k - 0.5) - 0.25) / e + 0.5, 0, 1)[..., None]; h = noise(n, 5, 101) * 1.2e-5 + noise(n, 40, 102) * 9e-5
    save("foam-hazard-stripe", dict(about="Yellow and black striped padding, soft foam with a leathery skin. Stripes run at 45 degrees and repeat every 0.10 m", roughness=0.62, normal_strength=0.8, size_m=[s, s], texels_per_m=n / s), color=enc((lin(rgb("#e2a816")) * t + lin(rgb("#1a1a1a")) * (1 - t)) * np.clip(1 + 0.03 * noise(n, 30, 103), 0.8, 1.2)[..., None]), normal=normal(h, s / n))


ALL = [enamel_black_cabinet, metal_aluminum_extruded, enamel_black_pebble, steel_brushed_dark, plastics, paint_bike_olive, metal_table_gray, bamboo_butcher_block, wood_pine_pale, cloth, dartboard_bristle, clock_dial_arabic, rubber_tire_tread, foam_hazard_stripe]
for f in ALL:
    if len(sys.argv) < 2 or f.__name__.replace("_", "-") in sys.argv[1:]: f()
