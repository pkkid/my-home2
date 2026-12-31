"""Pictures and prints of the two bedrooms and the hall bath, all drawn here, except the dancers, which are cut from the owner's video.

  uv run --with cairosvg --with pillow --with numpy assets/bedrooms-kit/pictures.py [name ...]
  uv run --with opencv-python-headless --with pillow --with numpy assets/bedrooms-kit/pictures.py dancers

The video shows character art, album covers, and photos of people here. These are our own designs of the same size, palette, and mood, without words or people."""
import io, json, math, pathlib, random, sys
import numpy as np
from PIL import Image, ImageFilter
ROOT = pathlib.Path(__file__).resolve().parents[2]; INK = "#26231f"
OWN = ("drawn by assets/bedrooms-kit/pictures.py", "made for this project")


def write(mid, img, size, ppm, about, source=OWN, rough=0.5, **more):
    d = ROOT / "materials" / mid; d.mkdir(exist_ok=True); img.convert("RGB").resize((round(size[0] * ppm), round(size[1] * ppm)), Image.LANCZOS).save(d / "color.jpg", quality=92)
    spec = {"id": mid, "about": about, "source": source[0], "license": source[1], "color": "#ffffff", "roughness": rough, "metallic": 0, "size_m": list(size), "texels_per_m": ppm, "files": {"color": "color.jpg"}, **more}
    (d / "material.json").write_text(json.dumps(spec, indent=2) + "\n"); print(mid, img.size)


def draw(w, h, body, px=2000):
    import cairosvg
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" stroke-linejoin="round" stroke-linecap="round">{body}</svg>'; k = px / max(w, h)
    return Image.open(io.BytesIO(cairosvg.svg2png(svg.encode(), output_width=round(w * k), output_height=round(h * k)))).convert("RGB")


def grain(img, amount=5, blur=0.6, seed=1):
    a = np.asarray(img).astype(np.float32); n = np.random.default_rng(seed).normal(0, 1, a.shape[:2]); n = np.asarray(Image.fromarray(n.astype(np.float32)).filter(ImageFilter.GaussianBlur(blur))) if False else n
    return Image.fromarray(np.clip(a + n[..., None] * amount, 0, 255).astype(np.uint8))


P = lambda pts, close=True: "M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + ("Z" if close else "")
def path(d, fill="none", stroke=INK, sw=2, more=""): return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" {more}/>'
def ell(x, y, a, b, fill="none", stroke=INK, sw=2, turn=0): return f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="{a:.1f}" ry="{b:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" transform="rotate({turn:.1f} {x:.1f} {y:.1f})"/>'
def rec(x, y, w, h, fill="none", stroke=INK, sw=2, r=0): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'
def g(x, y, k, body, turn=0): return f'<g transform="translate({x:.1f} {y:.1f}) rotate({turn:.1f}) scale({k:.3f})">{body}</g>'


def star(x, y, R, q, n, fill, sw=2, seed=0, stroke=INK):
    r = random.Random(seed); return path(P([(x + math.cos(math.pi * i / n) * (R * r.uniform(.8, 1.15) if i % 2 else q), y + math.sin(math.pi * i / n) * (R * r.uniform(.8, 1.15) if i % 2 else q)) for i in range(2 * n)]), fill, stroke, sw)


def cloud(x, y, w, h, fill="#f6f4ea", seed=1, sw=2.5):
    r = random.Random(seed); n = 11; pts = [(x + math.cos(a) * w / 2, y + math.sin(a) * h / 2) for a in (2 * math.pi * i / n for i in range(n))]; d = f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"
    for a, b in zip(pts, pts[1:] + pts[:1]): R = math.dist(a, b) * r.uniform(.52, .66); d += f"A{R:.1f},{R:.1f} 0 0 1 {b[0]:.1f},{b[1]:.1f}"
    return path(d + "Z", fill, INK, sw)


# ---------------------------------------------------------------- little doodles, each about 60 wide, standing on y = 0

def house(r, c):
    w, h = r.uniform(34, 60), r.uniform(34, 86); s = rec(-w / 2, -h, w, h, c) + (path(P([(-w / 2 - 6, -h), (0, -h - r.uniform(14, 30)), (w / 2 + 6, -h)]), r.choice(["#c9503f", "#8d8a86", "#e9e2cf", "#d9b24a"])) if r.random() < .7 else rec(-w / 2 - 4, -h - 6, w + 8, 6, "#8d8a86"))
    for i in range(int(h // 20)):
        for j in (-1, 1): s += rec(j * w / 4 - 5, -h + 7 + i * 19, 10, 11, r.choice(["#f7f3df", "#f7d96a", "#a9c6d8"]), sw=1.5)
    return s + rec(-5, -14, 10, 14, "#6d4a34", sw=1.5)
def tree(r, c): return rec(-4, -24, 8, 24, "#8a5c3a") + cloud(0, -46, 50, 46, r.choice(["#8fae5a", "#b7c97a", "#e9e2cf", "#6f9a68"]), r.randrange(99), 2)
def dog(r, c):
    f = r.choice(["#e9e2cf", "#b98553", "#f4f1e6", "#c9b79a"]); s = "".join(rec(x, -16, 6, 16, f) for x in (-18, -10, 8, 15)); return s + ell(0, -24, 25, 13, f) + path("M24,-28 q14,-4 12,-18", "none", INK, 4) + ell(-27, -38, 13, 11, f) + ell(-20, -36, 5, 10, "#6d4a34", turn=-20) + ell(-39, -36, 3, 2.5, INK, sw=0) + ell(-31, -42, 1.8, 1.8, INK, sw=0)
def rocket(r, c): return path("M-10,0 L-10,-34 Q0,-62 10,-34 L10,0Z", c) + ell(0, -32, 5, 5, "#bcd8e4") + path("M-10,-14 L-20,2 L-10,0Z M10,-14 L20,2 L10,0Z", "#c9503f") + path("M-7,1 L0,16 L7,1Z", "#f0b83c")
def cactus(r, c): return path("M-8,0 V-40 Q0,-54 8,-40 V0Z", "#7fa35c") + path("M-8,-16 H-18 V-30 M8,-22 H19 V-36", "none", "#7fa35c", 9) + path("M-3,-6 V-38 M3,-6 V-38", sw=1)
def balloon(r, c): return ell(0, -52, 20, 24, c) + path("M-12,-32 L-5,-14 M12,-32 L5,-14 M0,-28 V-14", sw=1.3) + rec(-7, -14, 14, 11, "#b98553") + path("M-20,-52 Q0,-44 20,-52", sw=1.5)
def cat(r, c): f = r.choice(["#8d8a86", "#e2a04b", "#f4f1e6"]); return path("M-14,0 Q-20,-34 0,-36 Q20,-34 14,0Z", f) + ell(0, -44, 14, 12, f) + path("M-12,-50 L-11,-64 L-2,-55Z M12,-50 L11,-64 L2,-55Z", f) + ell(-5, -45, 1.7, 2.4, INK, sw=0) + ell(5, -45, 1.7, 2.4, INK, sw=0) + path("M-3,-39 Q0,-36 3,-39", sw=1.4) + path("M14,-4 q18,-2 12,-22", sw=4)
def car(r, c): return path("M-32,-8 V-20 H-18 L-9,-33 H12 L20,-20 H32 V-8Z", c) + path("M-7,-30 H0 V-20 H-14Z M4,-30 H11 L16,-20 H4Z", "#bcd8e4", sw=1.5) + ell(-18, -7, 7, 7, "#3a3733") + ell(18, -7, 7, 7, "#3a3733")
def robot(r, c): return rec(-13, -32, 26, 24, c) + rec(-9, -52, 18, 16, "#c9c5bb") + ell(-4, -45, 2.2, 2.2, "#c9503f") + ell(4, -45, 2.2, 2.2, "#c9503f") + path("M0,-52 V-60 M-13,-26 L-24,-14 M13,-26 L24,-36 M-7,-8 V0 M7,-8 V0", sw=3) + ell(0, -62, 3, 3, "#f0b83c")
def shroom(r, c): return path("M-7,0 V-20 H7 V0Z", "#f4f1e6") + path("M-24,-18 Q-20,-46 0,-46 Q20,-46 24,-18Z", "#c9503f") + "".join(ell(x, y, 4, 3.4, "#f4f1e6", sw=1) for x, y in ((-11, -28), (3, -36), (13, -25)))
def flower(r, c): return path("M0,0 Q4,-14 0,-28 M1,-10 q10,-8 14,-2", "none", "#5f8a4c", 3) + "".join(ell(math.cos(a) * 8, -34 + math.sin(a) * 8, 6, 4.5, c, sw=1.4, turn=math.degrees(a)) for a in np.linspace(0, 5.24, 6)) + ell(0, -34, 4.5, 4.5, "#f0b83c", sw=1.4)
def note(r, c): return ell(-8, -4, 7, 5, INK, turn=-18) + ell(14, -9, 7, 5, INK, turn=-18) + path("M-1,-5 V-40 L21,-45 V-10", sw=3)


def tapestry():
    """A cartoon town below a big burst of yellow and red, under a pale blue sky: the crowded, hand drawn look of the real wall hanging."""
    r = random.Random(12); W = H = 1200; b = rec(0, 0, W, H, "#bcd6e2", sw=0); cs = ["#c9503f", "#d9b24a", "#8fb0c4", "#e9e2cf", "#b7c97a", "#c08aa6", "#e2a04b", "#f4f1e6"]
    for i in range(26): b += path(f"M{r.uniform(0, W):.0f},{r.uniform(0, 420):.0f} q30,-7 {r.uniform(50, 120):.0f},0", stroke="#8fb0c4", sw=2)
    for x, y, w, h, s in ((180, 250, 420, 200, 3), (1020, 230, 430, 190, 5), (600, 330, 700, 220, 8), (330, 330, 300, 150, 11), (880, 330, 320, 160, 6)): b += cloud(x, y, w, h, seed=s, sw=3.5)
    b += ell(600, 165, 285, 118, "#c79a2e", sw=5) + path("M330,140 Q600,60 870,140 M318,175 Q600,250 882,175 M600,47 V283 M455,62 Q415,165 455,268 M745,62 Q785,165 745,268", stroke="#8a6716", sw=3) + rec(545, 280, 110, 34, "#8d8a86", sw=4, r=9) + path("M885,165 L960,95 L950,165 L960,235Z", "#a87d20", sw=4)      # an airship
    b += g(1000, 425, 1.7, path("M-60,0 Q-40,-20 30,-14 L62,-40 L60,-4 Q40,14 -40,12Z", "#e9e2cf") + path("M-10,2 L10,38 L26,36 L14,2Z M-6,-14 L8,-34 L18,-33 L12,-13Z", "#c9503f") + "".join(ell(x, -6, 3, 3, "#8fb0c4", sw=1.2) for x in (-34, -22, -10, 2, 14)), -9)
    b += rec(0, 560, W, 640, "#ece7d8", sw=0) + path("M0,575 Q160,520 330,560 T660,550 T980,560 T1200,535 V700 H0Z", "#dfe0c0", sw=3)
    b += star(600, 610, 330, 135, 15, "#ecd24a", 4, 4) + star(600, 610, 190, 95, 12, "#f6eca0", 3, 9) + path("M520,610 Q565,500 505,400 Q600,445 640,372 Q660,450 705,405 Q650,510 690,610Z", "#c9503f", sw=4) + path("M560,600 Q590,520 570,450 M620,600 Q610,510 640,430 M655,600 Q645,540 670,470", stroke="#f0b83c", sw=7) + cloud(600, 640, 330, 110, "#f6f4ea", 21, 3.5)
    kinds = [house, house, tree, dog, cactus, cat, car, robot, shroom, flower, rocket, note]; rows = [(700, .62), (760, .72), (825, .84), (895, .95), (970, 1.05), (1050, 1.15), (1135, 1.25), (1200, 1.3)]
    for y, k in rows:
        x = r.uniform(-20, 20)
        while x < W + 30:
            if not (y < 740 and 420 < x < 780): b += g(x, y + r.uniform(-9, 9), k * r.uniform(.82, 1.1), r.choice(kinds)(r, r.choice(cs)), r.uniform(-5, 5))
            x += 62 * k * r.uniform(.8, 1.15)
        b += "".join(path(f"M{(q := r.uniform(0, W)):.0f},{y + 7 + r.uniform(-4, 8):.0f} h{r.uniform(12, 50):.0f}", sw=1.6) for _ in range(16))
    for x, y in ((95, 470), (255, 505), (905, 520), (1110, 545)): b += g(x, y, 1.0, balloon(r, r.choice(cs)))
    b += path("M385,1135 Q600,1055 815,1135 L800,1190 Q600,1115 400,1190Z", "#c4302b", sw=5) + "".join(star(460 + 70 * i, 1130 - 26 * math.sin((i + .6) * math.pi / 5), 15, 7, 5, "#f6f4ea", 2, i) for i in range(5))      # a red banner with stars where the real one has letters
    write("art-bedroom-2-tapestry", grain(draw(W, H, b, 2300), 4), (1.12, 1.12), 1900, "Our own cartoon town with an airship and a big yellow burst, printed on thin cloth", rough=0.9, translucency=0.06, sheen=0.1)


def fox():
    """A round orange fox with folded arms over a page of little pastel comic panels, on a blue ground."""
    r = random.Random(5); W, H = 580, 720; b = rec(0, 0, W, H, "#34507a", sw=0); pal = ["#f3b7c6", "#a7d3c9", "#f4dd8c", "#b9b3de", "#f1c59b", "#a9cfe8", "#cfe0a0"]; y = 34; cs = ["#c9503f", "#d9b24a", "#6f9cc0", "#9ab85a"]; things = [house, tree, dog, cat, car, flower, balloon, cactus, note]
    while y < H - 60:
        x, h = 34, 86; n = r.choice((4, 5, 5)); ws = [r.uniform(.8, 1.25) for _ in range(n)]; k = (W - 68 - 5 * (n - 1)) / sum(ws)
        for q in ws: w = q * k; b += rec(x, y, w, h, r.choice(pal), sw=2.4) + rec(x + 4, y + 4, w * .62, 15, "#fbf9f0", sw=1.2, r=6) + path(f"M{x + 9:.0f},{y + 10} h{w * .45:.0f} M{x + 9:.0f},{y + 14.5} h{w * .3:.0f}", sw=1.1, stroke="#77736b") + g(x + w * r.uniform(.4, .6), y + h - 4, .82, r.choice(things)(r, r.choice(cs))); x += w + 5
        y += h + 6
    o, d, c = "#e58a2a", "#a8541a", "#fbeed2"
    s = path("M70,560 Q215,530 232,430 Q256,340 214,335 Q190,460 70,480Z", o, sw=6) + path("M232,430 Q256,340 214,335 Q212,385 200,418Z", c, sw=5)       # tail
    s += path("M-92,560 Q-120,300 -58,240 H58 Q120,300 92,560Z", o, sw=6) + path("M-52,556 Q-66,350 0,320 Q66,350 52,556Z", c, sw=4) + ell(-52, 580, 62, 25, o, sw=6) + ell(56, 580, 62, 25, o, sw=6) + path("M-84,574 v14 M-68,572 v18 M86,574 v14 M70,572 v18", sw=4)
    s += path("M-96,330 Q-120,420 -10,412 L60,392 M96,330 Q126,410 20,424 L-56,404", "none", INK, 50) + path("M-96,330 Q-120,420 -10,412 L60,392 M96,330 Q126,410 20,424 L-56,404", "none", o, 39)
    s += path("M-128,150 L-140,-22 L-50,40Z M128,150 L140,-22 L50,40Z", o, sw=6) + path("M-116,100 L-122,22 L-76,56Z M116,100 L122,22 L76,56Z", "#4a3428", sw=3)
    s += path("M-140,140 Q-130,30 0,30 Q130,30 140,140 Q120,250 0,262 Q-120,250 -140,140Z", o, sw=6) + path("M-140,140 Q-70,150 -34,190 Q0,214 34,190 Q70,150 140,140 Q120,250 0,262 Q-120,250 -140,140Z", c, sw=4)
    s += "".join(path(f"M{e * 58 - 32},96 A32,30 0 0 0 {e * 58 + 32},96Z", "#fbf9f0", sw=5) + ell(e * 52, 105, 8, 8, INK, sw=0) for e in (-1, 1)) + path("M-94,97 H-22 M22,97 H94", stroke=d, sw=9) + ell(0, 178, 20, 14, INK, sw=0) + ell(-6, 173, 5, 3, "#8a857c", sw=0) + path("M0,192 V206 M-34,212 Q0,232 40,206", sw=5)
    s += "".join(path(f"M{e * 100},{282 + 0 * e} l{-e * 34},14 M{e * 98},478 l{-e * 32},4 M{e * 98},510 l{-e * 36},-2", stroke=d, sw=9) for e in (-1, 1))
    b += g(292, 82, .965, s); write("art-bedroom-2-fox", grain(draw(W, H, b, 1500), 3), (0.53, 0.67), 2000, "Our own cartoon fox over a page of comic panels", rough=0.45)


def hoop():
    """A player in red in the air on the way to the basket, a dark arena, a crowd of small lights and colors. A figure without a face."""
    r = random.Random(3); W, H = 1220, 900; b = '<defs><linearGradient id="a" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#17161a"/><stop offset=".55" stop-color="#3a383d"/><stop offset="1" stop-color="#1b1a1e"/></linearGradient><radialGradient id="l"><stop offset="0" stop-color="#d9d4cc" stop-opacity=".45"/><stop offset="1" stop-color="#d9d4cc" stop-opacity="0"/></radialGradient></defs>' + '<rect width="1220" height="900" fill="url(#a)"/>'
    b += path("M150,560 Q180,190 640,150 Q1050,130 1220,240 V600 H150Z", "#4b494f", sw=0) + "".join(f'<ellipse cx="{x}" cy="{y}" rx="{q}" ry="{q * .6}" fill="url(#l)"/>' for x, y, q in ((330, 70, 190), (980, 90, 220), (640, 300, 420)))
    for i in range(5200):
        t = r.random() ** .8; y = 500 + t * 330; q = 2.2 + 6.5 * t; x = r.uniform(0, W); c = r.choice(["#57535a", "#6d6a72", "#8f8a90", "#3a4358", "#c9c2ba", "#7d3a36", "#b9463e", "#28262b", "#46607e", "#2b2a30", "#e4ded4"]); b += ell(x, y, q * .75, q, c, sw=0) + (ell(x, y - q * 1.25, q * .45, q * .5, r.choice(["#8a6a55", "#b08d74", "#5c4335"]), sw=0) if r.random() < .55 else "")
    b += rec(0, 838, W, 62, "#7a3230", sw=0) + path("M0,842 H1220", stroke="#d9c9b8", sw=5) + path("M0,60 L250,82 M0,30 L250,48", stroke="#b8443c", sw=16) + path("M205,60 L345,86 V220 L205,206Z", "#c8c4be", "#e9e6e0", 7, 'fill-opacity=".45"') + path("M268,128 L318,136 V186 L268,180Z", "none", "#c4302b", 6) + ell(262, 212, 46, 11, "none", "#d2542c", 7) + "".join(path(f"M{262 + 44 * math.cos(a):.0f},{212 + 9 * math.sin(a):.0f} L{262 + 24 * math.cos(a + .5):.0f},292", stroke="#ece8e0", sw=2.5) for a in np.linspace(0, 5.8, 13)) + path("M0,205 H205", stroke="#77737a", sw=16)
    s, R = "#6b4636", "#c4252b"; limb = lambda d, c, w: path(d, "none", "#1a1412", w + 5) + path(d, "none", c, w)
    f = limb("M612,330 Q560,300 520,232 Q505,205 512,168", s, 30) + ell(505, 140, 31, 31, "#c9672e", sw=3) + path("M476,132 Q505,150 535,130 M500,110 Q512,140 505,170", sw=2.5) + limb("M690,330 Q742,362 762,300", s, 28)
    f += limb("M640,500 Q560,540 520,615 Q505,650 530,720", s, 40) + limb("M676,500 Q770,520 830,590 L905,650", s, 40) + path("M512,712 L556,706 L562,744 Q520,760 484,752 Q490,730 512,712Z", "#f0ede6", sw=3) + path("M890,628 L925,665 L950,700 Q935,712 912,700 L870,662Z", "#f0ede6", sw=3)
    f += path("M596,318 Q650,292 708,318 L700,420 Q706,470 712,520 L610,524 Q588,420 596,318Z", R, sw=4) + path("M604,470 Q560,510 548,560 L612,596 L652,528 L716,590 L782,528 Q720,500 708,470Z", R, sw=4) + path("M604,472 H708", stroke="#f0ede6", sw=7) + path("M556,552 L614,584 M724,578 L772,530 M612,330 L618,460 M694,330 L688,460", stroke="#f0ede6", sw=4) + limb("M650,310 V292", s, 24) + ell(646, 262, 28, 35, s, sw=4) + path("M618,254 Q620,222 650,224 Q678,228 674,262 Q650,244 618,254Z", "#1d1715", sw=0)
    im = draw(W, H, b, 1800); f = f'<g transform="translate(25 -12)">{f}</g>'; soft = im.filter(ImageFilter.GaussianBlur(2.2)); import cairosvg
    k = im.size[0] / W; top = Image.open(io.BytesIO(cairosvg.svg2png(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" stroke-linejoin="round" stroke-linecap="round">{f}</svg>'.encode(), output_width=im.size[0], output_height=im.size[1]))); soft.paste(top, (0, 0), top); im = soft.resize((1800, round(1800 * .61 / .91)))
    write("art-bedroom-2-hoop", grain(im, 6), (0.885, 0.585), 1900, "Our own drawing of a leap to the basket in a dark arena", rough=0.35)


def small():
    b = rec(0, 0, 130, 180, "#ebe6da", sw=0) + star(65, 62, 30, 14, 8, "#c9a24a", 2, 2) + path("M30,110 H100 M38,122 H92 M44,134 H86", stroke="#7d8794", sw=3) + ell(65, 156, 8, 8, "#34507a", sw=1.5); write("art-bedroom-2-star", draw(130, 180, b, 600), (0.118, 0.168), 2000, "A small print with a gold star")


def covers():
    r = random.Random(8); S = 310; N = 0.305; k = dict(ppm=1900, rough=0.4)
    b = rec(0, 0, S, S, "#f3efe6", sw=0) + rec(0, 78, S, 232, "#d6a07c", sw=0) + path("M0,200 Q80,120 160,170 T310,140 V310 H0Z", "#a65f3c", sw=0) + path("M0,245 Q90,190 170,232 T310,215 V310 H0Z", "#6d3626", sw=0) + ell(222, 128, 34, 34, "#f6dfc0", sw=0) + path("M60,310 V210 M60,250 q-26,-4 -26,-34 M60,236 q24,-4 26,-30", stroke="#2f3b27", sw=12) + path("M70,40 h58 M142,40 h20 M176,40 h64", stroke="#b0453c", sw=5); write("art-bedroom-2-cover-1", grain(draw(S, S, b, 700), 5), (N, N), about="Album sleeve: warm desert under a cream band", **k)
    b = rec(0, 0, S, S, "#14161f", sw=0) + "".join(rec(x, S - h, w, h, c, "#0b0c12", 2) for x, w, h, c in ((0, 70, 230, "#2b2a35"), (70, 58, 178, "#3d3029"), (128, 84, 250, "#262b3a"), (212, 98, 200, "#3a2c2a"))) + "".join(rec(x, y, 11, 15, r.choice(["#e9b949", "#d98c35", "#4a4c5a", "#2e2f3a"]), sw=0) for x in range(10, 300, 22) for y in range(96, 270, 27) if r.random() < .8 and y > 120) + ell(156, 66, 15, 19, "#f0c65a", "#6d5520", 4) + path("M156,0 V46", stroke="#6d5520", sw=4) + path("M0,300 H310", stroke="#5f5a50", sw=20) + '<ellipse cx="156" cy="70" rx="100" ry="80" fill="#f0c65a" fill-opacity=".14"/>'; write("art-bedroom-2-cover-2", grain(draw(S, S, b, 700), 6), (N, N), about="Album sleeve: a dark street with a yellow lamp", **k)
    b = rec(0, 0, S, S, "#5b5348", sw=0) + "".join(path(f"M0,{40 + i * 24} Q{80 + 10 * math.sin(i):.0f},{20 + i * 24} 155,{42 + i * 24} T310,{34 + i * 24}", stroke=c, sw=15) for i, c in enumerate(["#c08a5a", "#d6a878", "#e3bf95", "#c79a80", "#a9766a", "#87615c", "#6a514f", "#514345", "#3f383c", "#312e33", "#28272c"])) + ell(210, 96, 40, 40, "#efd2a4", sw=0); write("art-bedroom-2-cover-3", grain(draw(S, S, b, 700), 9), (N, N), about="Album sleeve: faded waves in sepia", **k)
    b = rec(0, 0, S, S, "#17161a", sw=0) + "".join(path(f"M{155 + 170 * math.cos(a):.0f},{170 + 170 * math.sin(a):.0f} L{155 + 60 * math.cos(a + .1):.0f},{170 + 60 * math.sin(a + .1):.0f}", stroke="#e8e4da", sw=r.uniform(1, 5)) for a in np.linspace(0, 6.2, 44)) + path("M155,240 Q60,170 100,120 Q135,95 155,138 Q175,95 210,120 Q250,170 155,240Z", "#b3202a", "#e8e4da", 5) + path("M108,165 L150,150 L146,182 L206,150", stroke="#17161a", sw=6) + "".join(ell(r.uniform(20, 290), r.uniform(20, 290), (q := r.uniform(1, 6)), q, "#b3202a", sw=0) for _ in range(38)); write("art-bedroom-2-cover-4", grain(draw(S, S, b, 700), 5), (N, N), about="Album sleeve: a red heart in black and white rays", **k)
    b = rec(0, 0, S, S, "#c9ccca", sw=0) + "".join(ell(155 + 46 * math.cos(a), 150 + 46 * math.sin(a), 54, 30, c, "#4b5150", 2.5, math.degrees(a)) for a, c in zip(np.linspace(0, 5.5, 8), ["#e4e5e2", "#d5d8d4"] * 4)) + "".join(ell(155 + 24 * math.cos(a), 150 + 24 * math.sin(a), 28, 17, "#f1f1ee", "#4b5150", 2, math.degrees(a)) for a in np.linspace(.3, 5.8, 7)) + ell(155, 150, 13, 13, "#6f8a7c", "#3d4a43", 3) + path("M155,310 Q165,260 158,215 M158,280 q46,-34 66,-14 q-20,30 -66,14", "#7d9486", "#3d4a43", 4); write("art-bedroom-3-cover-1", grain(draw(S, S, b, 700), 6), (N, N), about="Album sleeve: a gray flower with a green heart", **k)
    b = rec(0, 0, S, S, "#5a4a3e", sw=0) + rec(0, 190, S, 120, "#7d6a4c", sw=0) + '<circle cx="230" cy="90" r="120" fill="#f1cfa0" fill-opacity=".35"/>' + path("M88,250 Q100,170 84,110 L104,104 Q116,170 118,250Z", "#2c211b", sw=0) + "".join(cloud(x, y, w, w * .7, c, s, 0) for x, y, w, c, s in ((60, 80, 130, "#3b4430", 2), (150, 60, 140, "#4c5638", 7), (100, 30, 150, "#57613f", 4))) + "".join(ell(r.uniform(0, 310), r.uniform(205, 305), 4, 3, r.choice(["#f0a9b6", "#e8c0c6", "#d98b9c"]), sw=0) for _ in range(70)); write("art-bedroom-3-cover-2", grain(draw(S, S, b, 700), 7), (N, N), about="Album sleeve: an old tree in evening light and pink flowers", **k)
    b = rec(0, 0, S, S, "#7c6bb0", sw=0) + "".join(ell(155, 175, q, q, c, sw=0) for q, c in ((130, "#8a7abd"), (102, "#9a8aca"), (74, "#b0a1d8"), (46, "#c9bce6"))) + "".join(star(x, y, q, q * .42, 5, "#f1ecfa", 0, i, "none") for i, (x, y, q) in enumerate(((60, 60, 14), (250, 52, 20), (276, 214, 11), (38, 226, 17), (155, 175, 30)))); write("art-bedroom-3-cover-3", grain(draw(S, S, b, 700), 4), (N, N), about="Album sleeve: stars in lilac rings", **k)
    b = rec(0, 0, S, S, "#5f4f94", sw=0) + path("M60,60 H250 V250 H60Z", "#7362aa", sw=0) + path("M0,0 L60,60 M310,0 L250,60 M0,310 L60,250 M310,310 L250,250", stroke="#4a3d78", sw=3) + path("M0,310 L60,250 H250 L310,310Z", "#8a79c0", sw=0) + path("M150,60 V150", stroke="#2c2447", sw=3) + ell(150, 176, 28, 28, "#e4dcf6", "#2c2447", 4) + ell(162, 168, 24, 24, "#7362aa", sw=0); write("art-bedroom-3-cover-4", grain(draw(S, S, b, 700), 4), (N, N), about="Album sleeve: a paper moon in a lilac room", **k)


def deskmat():
    """Yellow, with pale bubbles, a starfish, and a small smiling submarine."""
    r = random.Random(4); W, H = 800, 340; b = rec(0, 0, W, H, "#dba63a", sw=0) + "".join(ell(r.uniform(0, W), r.uniform(0, H), (q := r.uniform(6, 46)), q * r.uniform(.8, 1), r.choice(["#e9cf5e", "#e4be4c", "#f0dc7c"]), sw=0) for _ in range(75)) + path("M0,300 Q110,262 240,300 T480,296 T800,286 V340 H0Z", "#c98f2c", sw=0)
    b += g(430, 175, 1.35, path("M-70,0 Q-70,-38 -10,-38 H30 Q72,-38 72,0 Q72,38 30,38 H-10 Q-70,38 -70,0Z", "#f3e04e", sw=4) + rec(-14, -58, 40, 21, "#f3e04e", sw=4, r=5) + path("M12,-58 V-76 H28", sw=6) + ell(34, -4, 15, 15, "#8cc6dc", sw=4) + ell(-6, -4, 15, 15, "#8cc6dc", sw=4) + ell(-1, -4, 5, 5, INK, sw=0) + ell(38, -4, 5, 5, INK, sw=0) + path("M4,18 Q16,28 28,17", sw=3.5) + path("M-70,0 L-94,-22 V22Z", "#c9503f", sw=4))
    b += g(160, 190, 1, star(0, 0, 58, 27, 5, "#e58a6a", 4, 3) + ell(-9, -6, 5, 7, INK, sw=0) + ell(11, -6, 5, 7, INK, sw=0) + path("M-10,10 Q1,19 12,9", sw=3.5), -14) + "".join(ell(x, y, q, q, "none", "#fbf0b8", 3) for x, y, q in ((590, 90, 14), (618, 58, 9), (640, 104, 7), (285, 80, 11), (300, 52, 6), (700, 180, 18), (728, 138, 9))) + "".join(path(f"M{x},318 q-14,-34 0,-62 q14,-28 0,-56", stroke="#7d9a4a", sw=9) for x in (690, 720, 60, 40)); write("print-mat-yellow-sea", grain(draw(W, H, b, 1500), 3), (0.8, 0.34), 1900, "Yellow gaming mat with our own little submarine and bubbles", rough=0.85)


def flowers():
    """Two flower prints for the hall bath, like the turquoise and the purple one in the primary bath."""
    for name, base, petal, light, seed in (("aqua", "#0f3b44", "#2fa7b8", "#8fe0e2", 3), ("plum", "#2b1a30", "#8b5a94", "#d3a9d2", 9)):
        r = random.Random(seed); S = 400; b = rec(0, 0, S, 300, base, sw=0)
        for ring, n, L, w in ((0, 9, 150, 46), (1, 8, 116, 38), (2, 7, 78, 28)):
            for i in range(n):
                a = 360 * i / n + ring * 21 + r.uniform(-5, 5); c = [petal, light, "#ffffff"][ring]; o = [.55, .55, .35][ring]; q = L * r.uniform(.9, 1.08)
                b += f'<g transform="translate(205 152) rotate({a:.0f})"><path d="M0,0 C{q * .3:.0f},{-w} {q * .8:.0f},{-w} {q:.0f},0 C{q * .8:.0f},{w} {q * .3:.0f},{w} 0,0Z" fill="{c}" fill-opacity="{o}"/>' + "".join(f'<path d="M8,0 Q{q * .5:.0f},{k * w * .5:.0f} {q * .9:.0f},{k * 3}" fill="none" stroke="{light}" stroke-opacity=".5" stroke-width="1.2"/>' for k in (-1, -.5, 0, .5, 1)) + "</g>"
        b += "".join(ell(205 + r.gauss(0, 9), 152 + r.gauss(0, 9), 3, 3, r.choice(["#f4e6a8", "#e7c95c"]), sw=0) for _ in range(45)); im = draw(S, 300, b, 900).filter(ImageFilter.GaussianBlur(1.3)); write(f"art-hall-bath-flower-{name}", grain(im, 5), (0.2, 0.15), 2000, f"Our own flower print, {name}")


def dancers():
    """The real print, flattened from three frames. The window mirrored in the glass moves from frame to frame, so each place is taken from a frame where it is clear."""
    import cv2
    w, h = 960, 460; q = np.float32([[0, 0], [w, 0], [w, h], [0, h]]); C = {"0229": [(344, 206), (587, 212), (583, 334), (347, 311)], "0228": [(328, 234), (559, 237), (555, 348), (330, 337)], "0230": [(167, 171), (433, 172), (431, 325), (193, 300)]}; A = {}
    for f, c in C.items(): im = cv2.imread(str(ROOT / f"build/frames/upstairs/{f}.jpg")).astype(np.float32) / 255; A[f] = cv2.warpPerspective(im, cv2.getPerspectiveTransform(np.float32(c) * 2, q), (w, h), flags=cv2.INTER_CUBIC)
    base = A["0229"]; gray = lambda a: cv2.GaussianBlur(cv2.cvtColor(np.clip(a, 0, 1), cv2.COLOR_BGR2GRAY), (0, 0), 3)
    for f in ("0228", "0230"):
        M = np.eye(3, dtype=np.float32)
        try: _, M = cv2.findTransformECC(gray(base), gray(A[f]), M, cv2.MOTION_HOMOGRAPHY, (3, 200, 1e-6), None, 7)
        except cv2.error as e: print("not aligned", f, e)
        A[f] = cv2.warpPerspective(A[f], M, (w, h), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
    b = lambda a, q: cv2.GaussianBlur(a, (0, 0), q); m = np.zeros((h, w), np.float32); m[:int(h * .30), int(w * .24):int(w * .63)] = 1; m = b(m, 14)[..., None]; C = np.clip(A["0230"], 0, 1); B = np.clip(base, 0, 1) ** 1.0
    C = C * (b(B, 90) + .01) / (b(C, 90) + .01); fine = C + .55 * (B - b(B, 5)); out = B * (1 - m) + np.clip(fine, 0, 1) * m; out = out + .5 * (out - b(out, 2.2)); out = out[4:int(h * .955), 10:w - 10]
    write("art-bedroom-3-dancers", Image.fromarray((np.clip(out, 0, 1)[..., ::-1] * 255).astype(np.uint8)), (0.235, 0.112), 2600, "Dancers resting, a print in a wide mat", ("the owner's wall art, from three video frames, cropped to the picture. The painting is from the 1880s", "public domain painting, only for this walkthrough"), 0.4)


ALL = [tapestry, fox, hoop, small, covers, deskmat, flowers]
if __name__ == "__main__":
    want = sys.argv[1:]
    for f in ALL + ([dancers] if "dancers" in want else []):
        if not want or f.__name__ in want: f()
