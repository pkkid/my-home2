"""Makes the printed and enameled surfaces of the kitchen appliances.
    uv run --with numpy --with pillow --with scipy materials/steel-brushed/make_kitchen.py [name ...]"""
import pathlib, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent)); import make; from make import noise, normal, save
make.SRC = "made for this project (materials/steel-brushed/make_kitchen.py)"
FONT = "/usr/share/fonts/liberation-sans-fonts/LiberationSans-Regular.ttf"


def liner():
    s = (1024, 1024); save("plastic-liner-white", {"color": "#eceeed", "roughness": 0.32, "roughness_range": [0.22, 0.42], "normal_strength": 0.3, "size_m": [0.3, 0.3], "texels_per_m": 1024, "about": "Molded white plastic inside a refrigerator"}, normal=normal(noise(s, 7, 7, 3) * 0.8, 0.12), roughness=0.5 + 0.12 * noise(s, 50, 50, 4) + 0.05 * noise(s, 2, 2, 5))


def side():
    s = (1024, 1024); save("enamel-gray-textured", {"color": "#55534f", "roughness": 0.45, "roughness_range": [0.34, 0.56], "normal_strength": 0.8, "size_m": [0.12, 0.12], "texels_per_m": 4096, "about": "Pebbled gray paint on the side of a refrigerator"}, normal=normal(noise(s, 5, 5, 6), 0.55), roughness=0.5 + 0.12 * noise(s, 9, 9, 7))


def oven():
    s = (1024, 1024); f = noise(s, 1.1, 1.1, 8); g = noise(s, 1.6, 1.6, 9); c = np.array([0.17, 0.185, 0.205]) + 0.006 * noise(s, 60, 60, 10)[..., None]; w = np.clip((f - 2.0) * 1.6, 0, 1)[..., None]; k = np.clip((g - 2.1) * 1.6, 0, 1)[..., None]
    c = c * (1 - w) + np.array([0.62, 0.64, 0.66]) * w; c = c * (1 - k) + np.array([0.06, 0.06, 0.07]) * k; save("enamel-oven-speckled", {"color": "#ffffff", "roughness": 0.24, "normal_strength": 0.3, "size_m": [0.25, 0.25], "texels_per_m": 3000, "about": "Blue gray porcelain with white flecks, inside an oven"}, color=c, normal=normal(noise(s, 14, 14, 11), 0.2), roughness=0.24 + 0.05 * noise(s, 30, 30, 12))


def cooktop():
    """Black glass, printed with fine gray dots and rings around the burners. One picture for the whole 0.70 x 0.52 m glass."""
    W, H = 2048, 1521; px = W / 0.70; S = 2; im = Image.new("L", (W * S, H * S), 0); d = ImageDraw.Draw(im); P = lambda x, y: ((x + 0.35) * px * S, (0.26 - y) * px * S)
    def ring(x, y, r, w=0.0016, v=150): cx, cy = P(x, y); R = r * px * S; d.ellipse((cx - R, cy - R, cx + R, cy + R), outline=v, width=int(w * px * S))
    def dots(x, y, r, step=0.0042, v=120):
        n = int(2 * np.pi * r / step)
        for i in range(n): cx, cy = P(x + r * np.cos(i * 2 * np.pi / n), y + r * np.sin(i * 2 * np.pi / n)); q = 0.0007 * px * S; d.ellipse((cx - q, cy - q, cx + q, cy + q), fill=v)
    for x, y, rs in ((-0.185, -0.12, (0.076, 0.118)), (0.185, -0.12, (0.076, 0.118)), (-0.185, 0.145, (0.076,)), (0.185, 0.145, (0.076,)), (0.0, 0.16, (0.062,))):
        for r in rs: ring(x, y, r); dots(x, y, r - 0.0045); dots(x, y, r - 0.0085, v=85); dots(x, y, r - 0.0125, v=55)
    f = ImageFont.truetype(FONT, int(0.0065 * px * S)); d.text(P(0, -0.247), "HOT SURFACE", font=f, fill=95, anchor="mm")
    a = np.asarray(im.resize((W, H), Image.LANCZOS), float) / 255; base = np.array([0.028, 0.028, 0.031]); c = base + a[..., None] * np.array([0.52, 0.52, 0.53]); r = 0.055 + 0.25 * a + 0.012 * np.clip(noise((H, W), 60, 60, 14), -1.5, 3)
    save("cooktop-black-print", {"color": "#ffffff", "roughness": 0.06, "size_m": [0.70, 0.52], "texels_per_m": 2900, "screen_reflections": True, "about": "Picture of the whole glass, uv 0 to 1"}, color=c, roughness=r)


ATLAS = 0.32                                                   # meters across the sheet of control panels
# name: (x, y, width, height) in meters from the lower left corner of the sheet
PANELS = {"range": (0.004, 0.224, 0.262, 0.092), "microwave": (0.004, 0.004, 0.092, 0.216), "toaster-oven": (0.100, 0.176, 0.216, 0.044), "coffee": (0.100, 0.112, 0.060, 0.060), "air-fryer": (0.164, 0.112, 0.120, 0.060)}


def panels():
    """Control panels, printed on black glass and on gray foil. No brand names."""
    N = 2048; S = 2; px = N * S / ATLAS; im = Image.new("RGB", (N * S, N * S), (9, 9, 10)); d = ImageDraw.Draw(im); rough = Image.new("L", (N * S, N * S), 20); rd = ImageDraw.Draw(rough)
    def at(p, x, y): a, b, w, h = PANELS[p]; return ((a + x) * px, (ATLAS - b - y) * px)
    def text(p, x, y, s, size=0.0026, c=(196, 200, 202), anchor="mm"): d.text(at(p, x, y), s, font=ImageFont.truetype(FONT, int(size * px)), fill=c, anchor=anchor)
    def rect(p, x0, y0, x1, y1, c=None, line=None, r=0.0, w=0.0003): a, b = at(p, x0, y1), at(p, x1, y0); d.rounded_rectangle((*a, *b), radius=r * px, fill=c, outline=line, width=max(1, int(w * px)))
    p = "range"                                                # the clock is drawn by the app, over x 0.085 to 0.150, y 0.050 to 0.076
    for i, s in enumerate(("Bake", "Broil", "Warm", "Clean")): text(p, 0.022 + 0.0185 * (i % 2) * 1.35, 0.072 - 0.020 * (i // 2), s)
    for i, s in enumerate(("1", "2", "3", "4", "5", "6", "7", "8", "9", "0")): text(p, 0.172 + 0.0155 * (i % 5), 0.072 - 0.020 * (i // 5), s, 0.0042)
    for i, s in enumerate(("Oven Light", "Timer", "Clock", "Lock", "Start", "Cancel Off")): text(p, 0.024 + 0.0425 * i, 0.018, s); rect(p, 0.012 + 0.0425 * i, 0.0105, 0.036 + 0.0425 * i, 0.0112, (120, 122, 124))
    p = "microwave"; m = 0.046                                 # clock over x 0.016 to 0.076, y 0.180 to 0.206
    for i, s in enumerate(("Popcorn", "Potato", "Reheat", "Defrost", "Beverage", "Vegetable")): text(p, 0.024 + 0.044 * (i % 2), 0.166 - 0.013 * (i // 2), s, 0.0031)
    for i, s in enumerate("123456789"): text(p, 0.022 + 0.024 * (i % 3), 0.120 - 0.0155 * (i // 3), s, 0.0062)
    text(p, m, 0.0735, "0", 0.0062); text(p, 0.022, 0.0735, "Clear", 0.0029); text(p, 0.070, 0.0735, "Power", 0.0029)
    for i, s in enumerate(("Timer", "Light", "Fan", "Add 30 s")): text(p, 0.024 + 0.044 * (i % 2), 0.054 - 0.013 * (i // 2), s, 0.0031)
    rect(p, 0.007, 0.010, 0.0435, 0.028, line=(110, 112, 114), r=0.003); rect(p, 0.0485, 0.010, 0.085, 0.028, line=(110, 112, 114), r=0.003); text(p, 0.0252, 0.019, "Stop", 0.0042); text(p, 0.0667, 0.019, "Start", 0.0042)
    for y in (0.1295, 0.0655, 0.0335): rect(p, 0.008, y, 0.084, y + 0.00025, (62, 63, 65))
    p = "toaster-oven"; a, b, w, h = PANELS[p]; g = (150, 151, 151); rect(p, -0.002, -0.002, w + 0.002, h + 0.002, g); rd.rectangle((*at(p, -0.002, h + 0.002), *at(p, w + 0.002, -0.002)), fill=95)
    for i, s in enumerate(("Bake", "Broil", "Roast", "Toast", "Bagel", "Pizza", "Cookies", "Warm", "Reheat", "Slices")): x = 0.016 + 0.021 * (i % 5); y = 0.029 - 0.015 * (i // 5); rect(p, x - 0.0085, y - 0.0045, x + 0.0085, y + 0.0045, (139, 140, 140), (112, 113, 113), 0.0015); text(p, x, y, s, 0.0027, (44, 44, 45))
    rect(p, 0.119, 0.010, 0.149, 0.034, (60, 62, 60), r=0.002)
    for i, s in enumerate(("Light", "Shade", "Up", "Down", "Start", "Stop")): x = 0.161 + 0.0205 * (i % 3); y = 0.029 - 0.015 * (i // 3); rect(p, x - 0.0085, y - 0.0045, x + 0.0085, y + 0.0045, (139, 140, 140), (112, 113, 113), 0.0015); text(p, x, y, s, 0.0027, (44, 44, 45))
    p = "coffee"; g = (168, 167, 165); rect(p, -0.002, -0.002, 0.062, 0.062, g); rd.rectangle((*at(p, -0.002, 0.062), *at(p, 0.062, -0.002)), fill=80)
    for x, y, s in ((0.010, 0.0545, "Hour"), (0.050, 0.0545, "Min"), (0.010, 0.0335, "Prog"), (0.050, 0.0335, "Bold"), (0.0155, 0.0135, "Single"), (0.0445, 0.0135, "12 cup"), (0.030, 0.0025, "On / Off")): text(p, x, y, s, 0.0022, (40, 40, 41))
    p = "air-fryer"
    for i, s in enumerate(("Fries", "Wings", "Fish", "Steak", "Veg", "Bake")): text(p, 0.012 + 0.0192 * i, 0.013, s, 0.0028, (90, 92, 94))
    for i, s in enumerate(("Temp", "Time", "Shake", "Start")): text(p, 0.0215 + 0.0257 * i, 0.028, s, 0.0028, (80, 82, 84))
    c = np.asarray(im.resize((N, N), Image.LANCZOS), float) / 255; r = np.asarray(rough.resize((N, N), Image.LANCZOS), float) / 255
    save("panel-print-kitchen", {"color": "#ffffff", "roughness": 0.1, "size_m": [ATLAS, ATLAS], "texels_per_m": 6400, "about": "Sheet of printed control panels. Places are in PANELS in the script"}, color=c, roughness=r)


def small():
    """Plain finishes with a little life in the shine."""
    s = (512, 512); save("metal-nickel-antique", {"color": "#8c847b", "metallic": 1.0, "roughness": 0.32, "roughness_range": [0.24, 0.46], "size_m": [0.1, 0.1], "texels_per_m": 5120, "about": "Aged nickel of cabinet handles and hinges, darker than new"}, color=(0.92 + 0.06 * noise(s, 16, 16, 45))[..., None] * np.ones(3), roughness=0.5 + 0.13 * noise(s, 12, 12, 46))
    for mid, color, lo, hi, about in (("enamel-blue-gray", "#566769", 0.30, 0.46, "Satin blue gray enamel"), ("plastic-black-gloss", "#0c0c0d", 0.10, 0.26, "Glossy black plastic")): save(mid, {"color": color, "roughness": (lo + hi) / 2, "roughness_range": [lo, hi], "size_m": [0.2, 0.2], "texels_per_m": 1300, "about": about}, roughness=0.5 + 0.11 * noise(s, 24, 24, 41) + 0.05 * noise(s, 3, 3, 42))
    y, x = np.mgrid[0:256, 0:256]; d = np.hypot((x % 32) - 16, ((y + 16 * ((x // 32) % 2)) % 32) - 16); k = np.clip((10.5 - d), 0, 1); c = (0.030 + 0.030 * (1 - k))[..., None] * np.array([1, 1, 1.03])
    save("microwave-window", {"color": "#ffffff", "roughness": 0.07, "size_m": [0.0144, 0.0144], "texels_per_m": 12000, "about": "Fine hole pattern behind dark glass"}, color=c)


if __name__ == "__main__":
    for f in sys.argv[1:] or ["liner", "side", "oven", "cooktop", "panels", "small"]: globals()[f]()
