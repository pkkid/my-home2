"""Cloths and other surfaces of the rec room.   uv run -q --with pillow --with numpy --with scipy assets/rec-room-kit/materials.py"""
import json, pathlib
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import gaussian_filter
M = pathlib.Path(__file__).resolve().parents[2] / "materials"; hx = lambda h: np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)


def save(mid, color, size, about, copy=None, source="made for this project (assets/rec-room-kit/materials.py)", lic="Original work", **spec):
    d = M / mid; d.mkdir(exist_ok=True); files = {"color": "color.jpg"}; im = color if isinstance(color, Image.Image) else Image.fromarray(np.clip(color, 0, 255).astype("uint8")); im.convert("RGB").save(d / "color.jpg", quality=92)
    for k in ("normal", "roughness"):
        if copy and (M / copy / f"{k}.jpg").exists(): (d / f"{k}.jpg").write_bytes((M / copy / f"{k}.jpg").read_bytes()); files[k] = f"{k}.jpg"
    (d / "material.json").write_text(json.dumps({"id": mid, "about": about, "source": source, "license": lic, "size_m": size, **spec, "files": files}, indent=2) + "\n"); print(mid)


def dyed(src, dark, light, amount=1.0):
    a = np.asarray(Image.open(M / src / "color.jpg").convert("L")).astype(float); lo, hi = np.percentile(a, [2, 98]); t = np.clip((a - lo) / (hi - lo), -.1, 1.1)[..., None]; t = .5 + (t - .5) * amount; return hx(dark) * (1 - t) + hx(light) * t


sofa = dict(copy="fabric-sofa-gray", size=[0.4, 0.4], sheen=0.25, sheen_roughness=0.5)
save("fabric-chenille-tan", dyed("fabric-sofa-gray", "8a6b49", "c9a97f", .6), about="Tan ribbed chenille of the rec room sofas", sheen_color="#d9c3a0", **sofa)
save("fabric-suede-taupe", dyed("fabric-sofa-gray", "65523f", "86705a", .45), about="Taupe brown suede cloth of the recliner", sheen_color="#9c8a7c", **sofa)
save("fabric-plush-slate", dyed("fabric-sofa-gray", "3d4853", "687784", .8), about="Slate blue plush throw", sheen_color="#aab6c2", **sofa)
r = np.random.default_rng(4); S = 1024
# ---- leaf print for pillows, repeats in both directions
im = Image.new("RGB", (S, S), (214, 198, 164)); tones = [(178, 142, 92), (150, 158, 122), (196, 168, 124), (126, 112, 80), (168, 178, 150)]
for k in range(46):
    x, y, a, L = r.uniform(0, S), r.uniform(0, S), r.uniform(0, 2 * np.pi), r.uniform(120, 230); c = tones[k % 5]
    for ox in (-S, 0, S):
        for oy in (-S, 0, S):
            d = ImageDraw.Draw(im); t = np.linspace(0, 1, 18); w = L * .20 * np.sin(np.pi * t ** .8); bend = L * .18 * np.sin(np.pi * t); u, v = np.array((np.cos(a), np.sin(a))), np.array((-np.sin(a), np.cos(a))); p0 = np.array((x + ox, y + oy)); A = [tuple(p0 + u * L * q + v * (b + e)) for q, b, e in zip(t, bend, w)]; B = [tuple(p0 + u * L * q + v * (b - e)) for q, b, e in zip(t, bend, w)]
            d.polygon(A + B[::-1], fill=c, outline=tuple(int(q * .8) for q in c)); d.line([tuple(p0 + u * L * q + v * b) for q, b in zip(t, bend)], fill=tuple(int(q * .75) for q in c), width=3)
weave = np.asarray(Image.open(M / "fabric-sofa-gray/color.jpg").convert("L").resize((S, S))).astype(float); weave = 1 + (weave / weave.mean() - 1) * .22; save("fabric-leaf-print", np.asarray(im.filter(ImageFilter.GaussianBlur(.8))) * weave[..., None], [0.5, 0.5], "Cream cloth with an original print of tan and sage leaves", copy="fabric-sofa-gray", sheen=0.1, sheen_color="#d9c9aa", sheen_roughness=0.6)
# ---- red rug with a cream scroll field and a border, 2.3 by 1.6 m
W, H = 1840, 1280; g = np.zeros((H, W)); yy, xx = np.mgrid[0:H, 0:W].astype(float); red, cream, dark = hx("6e1a26"), hx("b9a88f"), hx("35111a"); d0 = np.minimum(np.minimum(xx, W - 1 - xx), np.minimum(yy, H - 1 - yy)); im = Image.new("L", (W, H), 0); d = ImageDraw.Draw(im)
def spiral(cx, cy, R, turn, hand, w=7): t = np.linspace(0, 1, 60); a = turn + hand * t * 8.6; rad = R * (1 - t) ** .9; d.line([(cx + q * np.cos(b), cy + q * np.sin(b)) for q, b in zip(rad, a)], fill=255, width=w, joint="curve"); d.ellipse((cx - w, cy - w, cx + w, cy + w), fill=255)
P = 148
for i in range(-1, W // P + 2):
    for j in range(-1, H // P + 2):
        x, y = i * P + (j % 2) * P / 2, j * P; h = 1 if (i + j) % 2 else -1; spiral(x, y, 58, .6 * h, h); spiral(x + 62, y + 40, 32, 2.4, -h, 5)
        for a in range(5): b = a * 1.256; d.line((x + 74 * np.cos(b), y + 74 * np.sin(b), x + 58 * np.cos(b + .2), y + 58 * np.sin(b + .2)), fill=255, width=5); d.ellipse((x + 78 * np.cos(b) - 8, y + 78 * np.sin(b) - 8, x + 78 * np.cos(b) + 8, y + 78 * np.sin(b) + 8), fill=255)
field = gaussian_filter(np.asarray(im).astype(float) / 255, 1.2)[..., None]; c = red * (1 - field) + cream * field; b = Image.new("L", (W, H), 0); d = ImageDraw.Draw(b)
for x in range(70, W, 76): [d.regular_polygon((x, y, 24), 4, 45, fill=255) for y in (74, H - 74)]
for y in range(74, H, 76): [d.regular_polygon((x, y, 24), 4, 45, fill=255) for x in (74, W - 74)]
b = gaussian_filter(np.asarray(b).astype(float) / 255, 1.2)[..., None]; edge = red * .8 * (1 - b) + cream * b; m = (d0 < 128)[..., None]; c = np.where(m, edge, c)
for lo, hi, q in ((0, 14, dark), (14, 24, red), (24, 32, cream), (32, 40, dark), (110, 118, dark), (118, 128, cream), (128, 134, dark)): c = np.where(((d0 >= lo) & (d0 < hi))[..., None], q, c)
c = c * (1 + .10 * gaussian_filter(r.normal(size=(H, W)), (.6, 1.6)) / .3 * .35 + .05 * gaussian_filter(r.normal(size=(H, W)), 40) * 60 * .5)[..., None]; save("rug-scroll-red", c, [2.3, 1.6], "Red wool rug with an original cream scroll pattern and border", roughness=0.95, sheen=0.2, sheen_color="#b98a80", sheen_roughness=0.6)
# ---- barrel staves: aged oak, grain along u
a = np.asarray(Image.open(M / "wood-pine-knotty-amber/color.jpg").convert("L").resize((S, S))).astype(float) / 255; a = np.clip((a - a.mean()) * .8 + .5, 0, 1)[..., None]; st = np.clip(gaussian_filter(r.normal(size=(S, S)), (12, 40), mode="wrap") * 9, -1, 1)[..., None]
save("wood-barrel-oak", (hx("6a4a30") * (1 - a) + hx("c49a68") * a) * (1 + .10 * st), [0.9, 0.9], "Oak staves of a used wine barrel, grain along u", copy="wood-pine-knotty-amber", source="https://polyhaven.com/a/coated_pine_02, recolored by assets/rec-room-kit/materials.py", lic="CC0-1.0", roughness_range=[0.55, 0.8], normal_strength=0.7)
# ---- rush seat: four triangles of cord that run around
S2 = 768; y, x = np.mgrid[0:S2, 0:S2] / S2 - .5; q = np.where(np.abs(x) > np.abs(y), x, y); line = np.abs(((q * 34) % 1) - .5) * 2; tw = np.sin((np.where(np.abs(x) > np.abs(y), y, x) * 150 + q * 34 * 3)); v = .62 + .38 * np.sqrt(np.clip(1 - line ** 2, 0, 1)) + .05 * tw; n = gaussian_filter(r.normal(size=(S2, S2)), 3) * 4
save("rush-seat-natural", hx("a98a5c") * (v + .05 * n)[..., None], [0.48, 0.42], "Woven rush seat, one picture for the whole seat", roughness=0.85)
# ---- an old newspaper nobody can read, a red and navy striped throw
im = Image.new("RGB", (700, 900), (190, 170, 134)); d = ImageDraw.Draw(im); ink = (70, 60, 50)
for w0, y0, h in ((520, 40, 34), (600, 104, 26), (560, 142, 26)): 
    x = (700 - w0) / 2
    while x < (700 + w0) / 2: w = r.uniform(20, 60); d.rectangle((x, y0, x + w, y0 + h), fill=ink); x += w + 9
d.line((40, 90, 660, 90), ink, 2); d.rectangle((250, 190, 450, 360), fill=(120, 108, 88)); d.polygon([(250, 360), (250, 300), (330, 250), (390, 310), (450, 280), (450, 360)], fill=(84, 74, 60))
for c0 in range(5):
    x = 40 + c0 * 126; y = 190 if c0 not in (2,) else 380
    while y < 860:
        if not (c0 in (1, 3) and 184 < y < 372 and False): d.line((x, y, x + r.uniform(86, 112), y), (112, 98, 78), 3)
        y += 9
save("paper-newsprint-old", im.filter(ImageFilter.GaussianBlur(.7)), [0.35, 0.45], "Old newspaper with drawn lines instead of words", roughness=0.9)
c = np.zeros((1024, 1024, 3)); navy, rd, wh = hx("1d2c52"), hx("a51f2f"), hx("d8d5cc"); c[:] = navy
for lo, hi, q in ((150, 175, wh), (175, 300, rd), (300, 325, wh), (700, 725, wh), (725, 850, rd), (850, 875, wh)): c[lo:hi] = q
save("fabric-fleece-navy-red", c * weave[..., None], [1.0, 1.0], "Navy fleece with red and white stripes, our own design", copy="fabric-sofa-gray", sheen=0.3, sheen_color="#8f97b0", sheen_roughness=0.6)
# ---- wine red vinyl cover, a world map on wood for the globe
a = gaussian_filter(r.normal(size=(S, S)), 5, mode="wrap") * 12; save("vinyl-cover-brown", hx("41231d") * (1 + .10 * np.clip(a, -1, 1))[..., None], [0.5, 0.5], "Brown vinyl of the table cover", copy="leather-black", roughness=0.36, normal_strength=0.35)
