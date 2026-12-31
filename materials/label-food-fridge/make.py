"""Draws everything printed on food and drinks: made-up packages with plain product names, no brands, except for the owner's usual soda. Also the skins of fruit and vegetables.
    uv run --with numpy --with pillow --with scipy materials/label-food-fridge/make.py [cans labels freezer produce plain]"""
import pathlib, sys, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "steel-brushed")); import make; from make import noise, normal, save
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent)); from retro import front
make.SRC = "made for this project (materials/label-food-fridge/make.py)"
MO = "/usr/share/fonts/julietaula-montserrat-fonts/Montserrat-%s.otf"
arr = lambda im: np.asarray(im.convert("RGB"), float) / 255


class Sheet:
    """A drawing board in meters, y up, three times as fine as the result."""
    def __init__(s, w, h, px, bg): s.k = 3 * px / w; s.w, s.h, s.px = w, h, px; s.im = Image.new("RGB", (px * 3, round(px * 3 * h / w)), bg); s.d = ImageDraw.Draw(s.im)
    def p(s, x, y): return (x * s.k, (s.h - y) * s.k)
    def rect(s, x, y, w, h, c, r=0, line=None, lw=0.0004): a, b = s.p(x, y + h), s.p(x + w, y); s.d.rounded_rectangle((*a, *b), r * s.k, fill=c, outline=line, width=int(lw * s.k) if line else 0)
    def poly(s, pts, c): s.d.polygon([s.p(*q) for q in pts], fill=c)
    def disk(s, x, y, r, c, ry=None): ry = ry or r; s.d.ellipse((*s.p(x - r, y + ry), *s.p(x + r, y - ry)), fill=c)
    def text(s, x, y, t, size, c, font="Bold", anchor="mm", slant=0.0, stroke=0.0, sc=None, turn=0.0, squeeze=1.0):
        f = ImageFont.truetype(MO % font, max(6, int(size * s.k))); st = int(stroke * s.k); b = f.getbbox(t, stroke_width=st); w, h = b[2] - b[0] + 8, b[3] - b[1] + 8; L = Image.new("RGBA", (w, h), (0, 0, 0, 0)); ImageDraw.Draw(L).text((4 - b[0], 4 - b[1]), t, font=f, fill=c, stroke_width=st, stroke_fill=sc or c)
        if slant: e = int(abs(slant) * h); L = L.transform((w + e, h), Image.AFFINE, (1, slant, -slant * h if slant > 0 else 0, 0, 1, 0), Image.BICUBIC); w += e
        if squeeze != 1: w = int(w * squeeze); L = L.resize((w, h), Image.LANCZOS)
        if turn: L = L.rotate(turn, expand=True, resample=Image.BICUBIC); w, h = L.size
        X, Y = s.p(x, y); X -= {"l": 0, "m": w / 2, "r": w}[anchor[0]]; s.im.paste(L, (int(X), int(Y - h / 2)), L)
    def slice_(s, x, y, r, rind, pith, flesh, n=9, turn=0.0):
        s.disk(x, y, r, rind); s.disk(x, y, r * 0.91, pith)
        for i in range(n):
            a = turn + i * math.tau / n; h = math.pi / n * 0.86; pts = [(x + r * 0.10 * math.cos(a), y + r * 0.10 * math.sin(a))] + [(x + r * q * math.cos(a + h * t), y + r * q * math.sin(a + h * t)) for q, t in ((0.70, -0.92), (0.80, -0.80), (0.83, -0.4), (0.84, 0), (0.83, 0.4), (0.80, 0.80), (0.70, 0.92))]; s.poly(pts, flesh)
    def facts(s, x, y, w, h):
        """A block of tiny gray lines where the small print goes. Not readable on purpose."""
        s.rect(x, y, w, h, "#f7f7f4", line="#222222"); r = random.Random(int(x * 1e5)); s.rect(x + w * 0.06, y + h * 0.86, w * 0.7, h * 0.07, "#222222"); n = 11
        for i in range(n): q = y + h * (0.80 - 0.74 * i / n); s.rect(x + w * 0.06, q, w * r.uniform(0.35, 0.6), h * 0.022, "#555555"); s.rect(x + w * 0.80, q, w * 0.14, h * 0.022, "#555555"); s.rect(x + w * 0.06, q - h * 0.018, w * 0.88, h * 0.004, "#999999")
    def bars(s, x, y, w, h):
        s.rect(x, y, w, h, "#fbfbfb"); r = random.Random(3); q = x + w * 0.07
        while q < x + w * 0.9: b = r.choice((1, 1, 2, 3)) * w / 90; s.rect(q, y + h * 0.1, b, h * 0.8, "#111111"); q += b + r.choice((1, 2, 2)) * w / 90
    def done(s): return s.im.resize((s.px, round(s.px * s.h / s.w / 4) * 4), Image.LANCZOS)


CW, CH = math.pi * 0.0662, 0.118                               # once around the can, bottom to top


def can(mid, bg, front, about):
    s = Sheet(CW, CH, 2048, bg)
    half = Sheet(CW / 2, CH, 1024, bg); front(half, CW / 4)
    for i in (0, 1): s.im.paste(half.im, (i * half.im.width, 0))
    y = 0.0145; x = CW * 0.5; s.facts(x - 0.0085, 0.030, 0.017, 0.040); s.bars(-0.009 + CW, 0.030, 0.0, 0.0) if False else s.bars(0.0035, 0.034, 0.0135, 0.024); a = arr(s.done()); g = a.mean(2)
    save(mid, {"color": "#ffffff", "roughness": 0.30, "roughness_range": [0.24, 0.40], "metallic": 0.45, "size_m": [CW, CH], "texels_per_m": round(2048 / CW), "about": about}, color=a, roughness=0.45 + 0.08 * noise(g.shape, 50, 50, 3))


def cans():
    G1, G2, G3, Y, R_ = "#2fa238", "#1d7a2c", "#7fd03a", "#f6d62c", "#d3202b"
    can("can-art-citrus", "#eff1f3", front, "Wrap for a can of the owner's usual soda, uv 0 to 1. Drawn by us in retro.py")
    def orange(s, x):
        w = CW / 2; s.rect(x - w / 2, 0, w, CH, "#e9701a")
        for i in range(18): a = i * math.tau / 18; s.poly([(x, 0.066), (x + 0.12 * math.cos(a), 0.066 + 0.12 * math.sin(a)), (x + 0.12 * math.cos(a + 0.17), 0.066 + 0.12 * math.sin(a + 0.17))], "#f08a2a")
        s.slice_(x, 0.066, 0.0330, "#c9500c", "#fdf0d2", "#f7a12b", 11, 0.1); s.rect(x - 0.036, 0.0525, 0.072, 0.0265, "#20386b", r=0.004); s.text(x, 0.0705, "ORANGE", 0.0115, "#ffffff", "ExtraBold"); s.text(x, 0.0590, "CREAM SODA", 0.0062, "#f9c26b", "Bold"); s.text(x, 0.0115, "12 FL OZ (355 mL)", 0.0026, "#ffffff", "Bold"); s.rect(x - w / 2, 0.1105, w, 0.0075, "#20386b"); s.rect(x - w / 2, 0, w, 0.0055, "#20386b")
    def berry(s, x):
        w = CW / 2; s.rect(x - w / 2, 0, w, CH, "#eef1f3"); r = random.Random(9)
        for q, c in ((0.026, "#c9dbe9"), (0.018, "#8fb2d2"), (0.010, "#4a6fa8")): s.poly([(x - w / 2, 0)] + [(x - w / 2 + w * i / 40, q + 0.0032 * math.sin(i / 40 * math.tau * 2 + q * 200)) for i in range(41)] + [(x + w / 2, 0)], c)
        for bx, by, c in ((-0.012, 0.084, "#3f4f9a"), (0.004, 0.0895, "#4d5fae"), (0.013, 0.0800, "#3f4f9a"), (0.0005, 0.0775, "#5a6cba")):
            s.disk(x + bx, by, 0.0082, c); s.disk(x + bx + 0.001, by + 0.0015, 0.0030, "#2c386f")
            for i in range(5): a = i * math.tau / 5 + 0.3; s.poly([(x + bx + 0.001 + 0.0036 * math.cos(a), by + 0.0015 + 0.0036 * math.sin(a)), (x + bx + 0.001 + 0.0018 * math.cos(a + 0.5), by + 0.0015 + 0.0018 * math.sin(a + 0.5)), (x + bx + 0.001 + 0.0018 * math.cos(a - 0.5), by + 0.0015 + 0.0018 * math.sin(a - 0.5))], "#7f8dcb")
        s.poly([(x - 0.004, 0.0975), (x - 0.020, 0.1010), (x - 0.012, 0.0925)], "#5d9a55"); s.poly([(x + 0.004, 0.0985), (x + 0.021, 0.1020), (x + 0.012, 0.0930)], "#4c8a47"); s.text(x, 0.0580, "blueberry", 0.0125, "#2c3a7a", "Bold"); s.text(x, 0.0450, "SPARKLING WATER", 0.0046, "#4a6fa8", "Medium"); s.text(x, 0.0365, "no sugar  ·  no calories", 0.0028, "#4a6fa8", "Medium"); s.text(x, 0.0115, "12 FL OZ (355 mL)", 0.0026, "#ffffff", "Bold")
    can("can-art-orange", "#e9701a", orange, "Wrap for a soda can, uv 0 to 1. Original design"); can("can-art-blueberry", "#eef1f3", berry, "Wrap for a sparkling water can, uv 0 to 1. Original design")


A = 0.40                                                        # both label sheets are 0.40 m wide and high


def labels():
    """Sheet for the fridge. The regions are listed in assets/kit/groceries.py."""
    s = Sheet(A, A, 2048, "#f4f4f1"); r = random.Random(2)
    def milk(x, front):                                         # 0.092 x 0.180
        w, h = 0.092, 0.180; s.rect(x, 0, w, h, "#fbfbf8"); hill = lambda b, a, f, c: s.poly([(x, 0)] + [(x + w * i / 40, b + a * math.sin(i / 40 * math.pi * 2 * 0.5 * f + f)) for i in range(41)] + [(x + w, 0)], c)
        s.rect(x, 0.062, w, 0.118, "#cfe5f3"); s.disk(x + 0.070, 0.150, 0.010, "#fff3c0"); s.disk(x + 0.022, 0.140, 0.008, "#ffffff"); s.disk(x + 0.032, 0.143, 0.010, "#ffffff"); s.disk(x + 0.043, 0.139, 0.007, "#ffffff"); hill(0.066, 0.008, 2.0, "#9ccb72"); hill(0.056, 0.007, 1.3, "#6fb04f"); hill(0.040, 0.004, 2.6, "#2e6aa8"); s.rect(x, 0, w, 0.036, "#2e6aa8")
        if front:
            s.text(x + w / 2, 0.112, "Milk", 0.034, "#1f4f86", "ExtraBold"); s.text(x + w / 2, 0.089, "WHOLE", 0.0085, "#1f4f86", "Bold"); s.text(x + w / 2, 0.024, "vitamin D", 0.0075, "#ffffff", "Bold"); s.text(x + w / 2, 0.011, "HALF GALLON (1.89 L)", 0.0042, "#ffffff", "Medium")
        else: s.facts(x + 0.012, 0.072, 0.040, 0.080); s.bars(x + 0.060, 0.075, 0.022, 0.034); s.text(x + w / 2, 0.020, "keep cold", 0.0075, "#ffffff", "Bold")
    milk(0.0, True); milk(0.092, False)
    # orange juice, wrap 0.200 x 0.075
    x, y, w, h = 0.190, 0.0, 0.200, 0.075; s.rect(x, y, w, h, "#ffffff"); s.rect(x, y, w, 0.012, "#3f8f3b"); s.rect(x, y + h - 0.006, w, 0.006, "#f08a1c")
    for i in (0, 1): c = x + 0.05 + i * 0.1; s.slice_(c - 0.026, y + 0.040, 0.019, "#f08a1c", "#fff1cf", "#f9a937", 10, i); s.text(c + 0.018, y + 0.050, "Orange", 0.0110, "#d9660c", "ExtraBold"); s.text(c + 0.018, y + 0.037, "JUICE", 0.0100, "#3f8f3b", "ExtraBold"); s.text(c + 0.018, y + 0.026, "no pulp", 0.0050, "#777777", "Medium"); s.text(c, y + 0.006, "52 FL OZ (1.53 L)", 0.0040, "#ffffff", "Bold")
    # eggs, 0.110 x 0.050
    x, y, w, h = 0.190, 0.080, 0.110, 0.050; s.rect(x, y, w, h, "#f6ecd6"); s.rect(x + 0.002, y + 0.002, w - 0.004, h - 0.004, "#f6ecd6", line="#9a5b2c", lw=0.0007); s.text(x + w / 2, y + 0.031, "Brown Eggs", 0.0135, "#8a4a20", "ExtraBold"); s.text(x + w / 2, y + 0.015, "ONE DOZEN  ·  LARGE", 0.0052, "#8a4a20", "Bold")
    # jars and bottles: x, y, w, h, ground, ink, big, small
    def tag(x, y, w, h, bg, ink, big, small, size, edge=None): s.rect(x, y, w, h, bg); s.rect(x + 0.0015, y + 0.0015, w - 0.003, h - 0.003, bg, line=edge or ink, lw=0.0006, r=0.002); s.text(x + w / 2, y + h * 0.58, big, size, ink, "ExtraBold"); s.text(x + w / 2, y + h * 0.25, small, size * 0.42, ink, "Medium")
    tag(0.190, 0.135, 0.060, 0.070, "#fbf5e9", "#b3171c", "Ketchup", "TOMATO, 20 OZ", 0.0110); tag(0.255, 0.135, 0.060, 0.055, "#fff8df", "#8a5a05", "Mustard", "YELLOW, 14 OZ", 0.0105); tag(0.320, 0.135, 0.060, 0.060, "#f4efe2", "#5a2116", "Soy Sauce", "10 FL OZ", 0.0088); tag(0.190, 0.210, 0.070, 0.050, "#fff9f2", "#8b1f3f", "Raspberry", "JAM, 12 OZ", 0.0105); tag(0.265, 0.210, 0.060, 0.060, "#eef4e4", "#3d6b2e", "Ranch", "DRESSING, 16 OZ", 0.0120); tag(0.330, 0.210, 0.055, 0.055, "#f9e3a6", "#a01c14", "Hot Sauce", "PEPPER, 5 OZ", 0.0082); tag(0.0, 0.185, 0.070, 0.045, "#f6f2e6", "#4b5e23", "Pickles", "DILL CHIPS, 16 OZ", 0.0125)
    # dairy, dips, and jars on the top shelves
    for i, (bg, ink, name) in enumerate((("#fdf1f3", "#b52a4a", "Strawberry"), ("#eef2fb", "#3a4f9a", "Blueberry"))):
        x = i * 0.1; s.rect(x, 0.290, 0.100, 0.050, bg); s.rect(x, 0.290, 0.100, 0.006, ink); s.text(x + 0.05, 0.325, "YOGURT", 0.0062, "#6b6b68", "Bold"); s.text(x + 0.05, 0.313, name, 0.0100, ink, "ExtraBold"); [s.disk(x + q, 0.302 + (k % 2) * 0.002, 0.0030, ink) for k, q in enumerate((0.040, 0.047, 0.054, 0.061))]
    tag(0.205, 0.290, 0.080, 0.050, "#f7efd9", "#8a6a1f", "Hummus", "CLASSIC, 10 OZ", 0.0120); tag(0.290, 0.290, 0.105, 0.050, "#eaf2fa", "#24508a", "Cream Cheese", "SPREAD, 8 OZ", 0.0115)
    tag(0.0, 0.345, 0.130, 0.055, "#fdf6d8", "#1f5a8c", "Butter", "SALTED, 4 STICKS", 0.0190); tag(0.135, 0.345, 0.070, 0.050, "#fbeee2", "#a02c14", "Salsa", "MEDIUM, 16 OZ", 0.0140); tag(0.210, 0.345, 0.070, 0.050, "#f3f3e2", "#4d5a1e", "Olives", "GREEN, 10 OZ", 0.0130); tag(0.285, 0.345, 0.110, 0.055, "#fdf0dc", "#b4590c", "Cheddar", "SHARP, 16 OZ", 0.0165)
    tag(0.0, 0.234, 0.060, 0.050, "#fdf9d2", "#7a6a00", "Lemon", "JUICE, 8 FL OZ", 0.0125); tag(0.065, 0.234, 0.055, 0.050, "#f3ecdf", "#6b3f1e", "Cream", "HALF PINT", 0.0120); tag(0.125, 0.234, 0.060, 0.050, "#e9f5ec", "#2b6b45", "Pesto", "BASIL, 7 OZ", 0.0125)
    a = arr(s.done()); save("label-food-fridge", {"color": "#ffffff", "roughness": 0.38, "roughness_range": [0.3, 0.5], "size_m": [A, A], "texels_per_m": 5120, "about": "Sheet of printed labels with plain product names. Each label has its own place"}, color=a, roughness=0.5 + 0.08 * noise((512, 512), 20, 20, 5))


def freezer():
    s = Sheet(A, A, 2048, "#eeeeee"); r = random.Random(5)
    def snow(x, y, w, h, n=40):
        for _ in range(n): s.disk(x + r.uniform(0.002, w - 0.002), y + r.uniform(0.002, h - 0.002), r.uniform(0.0004, 0.0012), "#ffffff")
    # peas 0.150 x 0.190 and its side 0.040 x 0.190
    s.rect(0, 0, 0.190, 0.190, "#2f7d3a"); snow(0, 0.0, 0.150, 0.190, 60); s.disk(0.075, 0.062, 0.060, "#e9efe4", 0.040); s.disk(0.075, 0.064, 0.054, "#d7e2d0", 0.035)
    for _ in range(150): a, q = r.uniform(0, math.tau), math.sqrt(r.random()); X, Y = 0.075 + 0.045 * q * math.cos(a), 0.068 + 0.026 * q * math.sin(a); s.disk(X, Y, 0.0050, "#4f8f2c"); s.disk(X - 0.0006, Y + 0.0009, 0.0040, r.choice(("#7cc043", "#6fb33a", "#8bcb52"))); s.disk(X - 0.0016, Y + 0.002, 0.0010, "#c5e89c")
    s.text(0.075, 0.155, "Garden", 0.0190, "#ffffff", "Bold"); s.text(0.075, 0.130, "PEAS", 0.0300, "#f7e36b", "ExtraBold"); s.text(0.075, 0.012, "NET WT 12 OZ (340 g)", 0.0048, "#ffffff", "Medium"); s.text(0.170, 0.095, "Garden PEAS", 0.0140, "#ffffff", "ExtraBold", turn=90)
    # waffles 0.200 x 0.130 and side 0.200 x 0.055
    s.rect(0.195, 0, 0.200, 0.190, "#f2c14b"); snow(0.195, 0, 0.0, 0.0, 0) if False else None
    for cx, cy in ((0.345, 0.062), (0.318, 0.050)):
        s.disk(cx, cy, 0.041, "#a8651f"); s.disk(cx, cy, 0.039, "#d99a45")
        for i in range(-3, 4):
            for j in range(-3, 4):
                X, Y = cx + i * 0.0105, cy + j * 0.0105
                if math.hypot(X - cx, Y - cy) < 0.034: s.rect(X - 0.0037, Y - 0.0037, 0.0074, 0.0074, "#b87428", r=0.001); s.rect(X - 0.0030, Y - 0.0036, 0.0064, 0.0058, "#c68433", r=0.001)
    s.rect(0.322, 0.052, 0.014, 0.012, "#fbe58f", r=0.002); s.text(0.246, 0.098, "Waffles", 0.0210, "#7a3410", "ExtraBold"); s.text(0.236, 0.078, "BUTTERMILK", 0.0075, "#7a3410", "Bold"); s.text(0.232, 0.014, "10 COUNT", 0.0065, "#7a3410", "Bold"); s.rect(0.195, 0.131, 0.200, 0.059, "#e3ab30"); s.text(0.295, 0.160, "Buttermilk Waffles", 0.0150, "#7a3410", "ExtraBold")
    # ice cream wrap 0.390 x 0.085
    x, y, w, h = 0.0, 0.195, 0.390, 0.085; s.rect(x, y, w, h, "#fbf4e6")
    for i in range(26): s.rect(x + i * w / 26, y + h - 0.016, w / 52, 0.016, "#d98aa0")
    for i in (0, 1, 2): c = x + w * (i + 0.5) / 3; s.text(c, y + 0.046, "Strawberry", 0.0165, "#b23a57", "ExtraBold"); s.text(c, y + 0.028, "ICE CREAM", 0.0080, "#6d4a3a", "Bold"); s.text(c, y + 0.010, "1.5 QT (1.42 L)", 0.0042, "#6d4a3a", "Medium")
    # vegetable pizza 0.255 x 0.115 (cropped front) and long side 0.255 x 0.0
    x, y, w, h = 0.0, 0.285, 0.255, 0.034; s.rect(x, y, w, h, "#a3231d"); s.text(x + 0.075, y + h / 2, "Garden Pizza", 0.0165, "#ffffff", "ExtraBold"); s.text(x + 0.195, y + h / 2, "THIN CRUST, 15 OZ", 0.0070, "#f6d48c", "Bold")
    x, y, w, h = 0.260, 0.285, 0.110, 0.110; s.rect(x, y, w, h, "#a3231d"); c = (x + w / 2, y + 0.047); s.disk(*c, 0.044, "#c98c43"); s.disk(*c, 0.040, "#c43a1f"); s.disk(*c, 0.038, "#f0d38a")
    for _ in range(60): a, q = r.uniform(0, math.tau), 0.036 * math.sqrt(r.random()); X, Y = c[0] + q * math.cos(a), c[1] + q * math.sin(a); s.disk(X, Y, r.uniform(0.0012, 0.0034), r.choice(("#d9482a", "#4f8b34", "#f7e6b0", "#e8b95a", "#3d6f2b", "#c43a1f")))
    s.text(x + w / 2, y + 0.100, "Garden Pizza", 0.0130, "#ffffff", "ExtraBold")
    a = arr(s.done()); save("label-food-freezer", {"color": "#ffffff", "roughness": 0.42, "roughness_range": [0.34, 0.55], "size_m": [A, A], "texels_per_m": 5120, "about": "Sheet of printed freezer packages with plain product names. Each side has its own place"}, color=a, roughness=0.5 + 0.08 * noise((512, 512), 20, 20, 6))


CELLS = ["apple", "orange", "lemon", "grape", "pepper-red", "pepper-yellow", "carrot", "cucumber", "broccoli", "broccoli-stalk", "lettuce", "stem", "soup", "rice", "berries", "pasta"]


def produce():
    """Sixteen skins in one 4 x 4 sheet, each 0.15 m wide. Row 0 is at the bottom."""
    n = 512; s = (n, n); C = np.zeros((4 * n, 4 * n, 3)); Rg = np.full((4 * n, 4 * n), 0.4); H = np.zeros((4 * n, 4 * n)); y, x = np.mgrid[0:n, 0:n] / n; mix = lambda a, b, t: np.array(a) * (1 - t[..., None]) + np.array(b) * t[..., None]; N = lambda sx, sy, k: noise(s, sx, sy, k); u = lambda a: np.clip(a, 0, 1)
    streak = N(3, 40, 1)
    def put(name, c, r, h=0.0): i = CELLS.index(name); a, b = (3 - i // 4) * n, (i % 4) * n; C[a:a + n, b:b + n] = np.clip(c, 0, 1); Rg[a:a + n, b:b + n] = r; H[a:a + n, b:b + n] = h
    put("apple", mix(mix((0.52, 0.05, 0.06), (0.74, 0.17, 0.10), u(0.45 + 0.28 * streak)), (0.80, 0.60, 0.22), u(N(60, 60, 2) * 0.5 - 0.35) * 0.8 + u(N(1.3, 1.3, 3) - 2.6) * 0.8), 0.22 + 0.03 * N(20, 20, 4))
    pore = N(2.2, 2.2, 5); put("orange", mix((0.86, 0.40, 0.04), (0.95, 0.53, 0.08), u(0.5 + 0.2 * N(50, 50, 6) + 0.1 * pore)), 0.38 + 0.02 * pore, 0.9 * np.minimum(pore, 0.4)); put("lemon", mix((0.88, 0.70, 0.08), (0.95, 0.83, 0.20), u(0.5 + 0.25 * N(50, 50, 7) + 0.08 * pore)), 0.36 + 0.02 * pore, 0.7 * np.minimum(N(2.6, 2.6, 8), 0.4))
    put("grape", mix((0.42, 0.54, 0.16), (0.62, 0.70, 0.30), u(0.5 + 0.3 * N(40, 40, 9))), 0.26 + 0.06 * N(12, 12, 10)); put("pepper-red", mix((0.60, 0.035, 0.03), (0.72, 0.07, 0.04), u(0.5 + 0.3 * N(40, 80, 11))), 0.13 + 0.015 * N(15, 15, 12)); put("pepper-yellow", mix((0.88, 0.60, 0.03), (0.94, 0.72, 0.08), u(0.5 + 0.3 * N(40, 80, 13))), 0.13 + 0.015 * N(15, 15, 14))
    rg = u(N(60, 1.4, 15) - 1.2); put("carrot", mix((0.84, 0.36, 0.06), (0.93, 0.48, 0.12), u(0.5 + 0.2 * N(60, 5, 16))) * (1 - 0.25 * rg[..., None]), 0.45 + 0.05 * rg, -0.8 * rg + 0.1 * N(40, 2, 17)); st = N(4, 90, 18); put("cucumber", mix((0.055, 0.15, 0.045), (0.17, 0.32, 0.10), u(0.35 + 0.28 * st)), 0.30, 0.8 * u(N(3, 3, 19) - 1.6))
    b = N(1.6, 1.6, 20); put("broccoli", mix((0.07, 0.15, 0.05), (0.22, 0.36, 0.13), u(0.42 + 0.26 * b + 0.12 * N(25, 25, 21))), 0.75, 2.2 * b); put("broccoli-stalk", mix((0.42, 0.55, 0.26), (0.58, 0.68, 0.38), u(0.5 + 0.2 * N(6, 80, 22))), 0.55, 0.3 * N(4, 60, 23))
    v = np.abs(x - 0.5); rib = np.exp(-(v / 0.045) ** 2); vein = u((np.abs(((y * 9 + v * 6) % 1) - 0.5) * 2 - 0.86) / 0.14) * u(v * 12); t = u(0.25 + 1.25 * (y - 0.1) + 0.12 * N(30, 30, 24)); c = mix((0.78, 0.84, 0.55), (0.30, 0.50, 0.12), t); c = mix((1, 1, 1), (1, 1, 1), t) * c; c = c * (1 - 0.35 * vein[..., None]) + np.array([0.70, 0.80, 0.45]) * 0.35 * vein[..., None]; c = c * (1 - 0.85 * rib[..., None]) + np.array([0.86, 0.90, 0.72]) * 0.85 * rib[..., None]; put("lettuce", c, 0.36, 3.0 * rib - 1.4 * vein + 0.5 * N(10, 10, 25)); put("stem", mix((0.20, 0.28, 0.09), (0.36, 0.44, 0.17), u(0.5 + 0.25 * N(5, 50, 26))), 0.55, 0.3 * N(4, 50, 27))
    put("soup", mix((0.62, 0.15, 0.04), (0.76, 0.27, 0.08), u(0.5 + 0.3 * N(30, 30, 28))) + 0.10 * u(N(4, 4, 29) - 1.7)[..., None], 0.20, 0.4 * N(12, 12, 30)); q = N(2.6, 5, 31); put("rice", mix((0.70, 0.66, 0.56), (0.93, 0.91, 0.84), u(0.55 + 0.35 * q)), 0.55, 2.6 * q)
    yy, xx = np.mgrid[0:n, 0:n]; g = 64; d = np.hypot((xx + (yy // g % 2) * g / 2) % g - g / 2, yy % g - g / 2) / (g / 2); put("berries", mix((0.10, 0.12, 0.27), (0.30, 0.34, 0.55), u(1 - d + 0.12 * N(5, 5, 32))) * (1 - 0.8 * u((d - 0.88) * 8))[..., None], 0.5, 14 * np.sqrt(u(1 - d * d))); q = N(14, 3, 33); put("pasta", mix((0.72, 0.50, 0.20), (0.91, 0.76, 0.42), u(0.55 + 0.3 * q)), 0.35, 3.2 * q)
    save("produce-skins", {"color": "#ffffff", "roughness": 0.4, "size_m": [0.6, 0.6], "normal_strength": 0.8, "texels_per_m": 3413, "about": "Sixteen skins in a 4 x 4 sheet, bottom row first: " + ", ".join(CELLS)}, color=C, normal=normal(H, 0.45), roughness=Rg)


def plain():
    mk = lambda mid, c, r, about, **k: save(mid, {"color": c, "roughness": r, "about": about, **k})
    mk("plastic-yellow-gloss", "#e9b41a", 0.24, "Glossy yellow squeeze bottle"); mk("pickles-green", "#6d7a26", 0.16, "Dill pickles in brine, seen through a jar"); mk("salsa-red", "#8f2614", 0.16, "Tomato salsa seen through a jar"); mk("olives-green", "#858433", 0.16, "Green olives seen through a jar"); mk("pesto-green", "#48591c", 0.22, "Pesto seen through a jar"); mk("cheese-cheddar", "#e39a2e", 0.34, "Cheddar cheese in clear film"); mk("juice-orange", "#ee8f1b", 0.10, "Orange juice seen through a clear bottle"); mk("sauce-soy-dark", "#170b07", 0.07, "Soy sauce in a glass bottle"); mk("sauce-pepper-red", "#a8230d", 0.09, "Hot sauce in a glass bottle"); mk("jam-raspberry", "#4a0713", 0.08, "Jam in a glass jar"); mk("dressing-cream", "#efe9d8", 0.12, "Creamy dressing in a clear bottle"); mk("pickle-green", "#6f7f2c", 0.10, "Pickles and brine in a glass jar"); mk("plastic-blue-satin", "#2e5f94", 0.34, "Blue lids"); mk("drink-citrus", "#b9c83a", 0.05, "Greenish yellow soda"); mk("glass-container", "#eef3f2", 0.04, "Clear food boxes, one sheet with outward faces", kind="glass"); mk("metal-can-end", "#c4c6c8", 0.24, "Bare aluminum of drink cans", metallic=1.0); mk("paper-carton-white", "#f3f3ef", 0.40, "Coated carton of milk and juice")
    s = (512, 512); save("pulp-gray", {"color": "#9b968c", "roughness": 0.92, "size_m": [0.1, 0.1], "normal_strength": 1.0, "texels_per_m": 5120, "about": "Molded paper of egg cartons"}, color=np.ones((*s, 3)) * (0.90 + 0.035 * noise(s, 3, 3, 1) + 0.03 * noise(s, 1, 1, 2))[..., None], normal=normal(noise(s, 2.5, 2.5, 3), 0.5)); sp = np.clip(noise(s, 2, 2, 4) - 2.2, 0, 1); save("eggshell-brown", {"color": "#c08a60", "roughness": 0.52, "size_m": [0.06, 0.06], "normal_strength": 0.4, "texels_per_m": 8533, "about": "Brown eggs"}, color=(0.93 + 0.03 * noise(s, 40, 40, 5) - 0.18 * sp)[..., None] * np.ones(3), normal=normal(noise(s, 1.5, 1.5, 6), 0.12))


if __name__ == "__main__":
    for f in sys.argv[1:] or ["cans", "labels", "freezer", "produce", "plain"]: globals()[f]()
