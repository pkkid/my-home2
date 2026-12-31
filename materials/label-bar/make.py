"""Labels of the bar and of the cookout, with made-up names, and the look of bread, meat, and marshmallows. One sheet for bottles, one for packages.
    uv run -q --with numpy --with pillow --with scipy materials/label-bar/make.py"""
import importlib.util, math, pathlib, random, sys
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("labels", ROOT / "label-food-fridge/make.py"); L = importlib.util.module_from_spec(spec); sys.modules["labels"] = L; spec.loader.exec_module(L)
from make import noise, normal, save
import make; make.SRC = "made for this project (materials/label-bar/make.py)"
Sheet, arr = L.Sheet, L.arr
rgb = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])
A = 0.40


def bottles():
    """Eight labels, 0.090 x 0.090 each, in two rows. assets/bar-kit/kit.py knows their places."""
    s = Sheet(A, A / 2, 2048, "#e9e4d6")
    def base(i, bg): x, y = (i % 4) * 0.1, (i // 4) * 0.1; s.rect(x, y, 0.1, 0.1, bg); return x + 0.05, y
    def frame(x, y, c, w=0.0007, m=0.008): s.rect(x - 0.05 + m, y + m, 0.1 - 2 * m, 0.1 - 2 * m, None, line=c, lw=w)
    x, y = base(0, "#efe3c4"); frame(x, y, "#5a2f16", 0.0010); frame(x, y, "#5a2f16", 0.0004, 0.0105); s.text(x, y + 0.075, "OLD", 0.0085, "#5a2f16", "Bold"); s.text(x, y + 0.058, "Porchlight", 0.0150, "#5a2f16", "Black", slant=0.12, squeeze=0.82); s.rect(x - 0.032, y + 0.0385, 0.064, 0.0085, "#5a2f16"); s.text(x, y + 0.0428, "STRAIGHT WHISKEY", 0.0056, "#efe3c4", "Bold"); s.text(x, y + 0.029, "aged six summers in oak", 0.0043, "#5a2f16", "Medium"); s.text(x, y + 0.018, "750 mL", 0.0045, "#5a2f16", "Bold")
    x, y = base(1, "#f3f5f1"); [s.disk(x + 0.030 * math.cos(a), y + 0.058 + 0.026 * math.sin(a), 0.0035, "#5f8a5a") for a in np.arange(0, 6.28, 0.42)]; [s.disk(x + 0.034 * math.cos(a), y + 0.058 + 0.030 * math.sin(a), 0.0020, "#33548c") for a in np.arange(0.2, 6.28, 0.42)]; s.text(x, y + 0.064, "Hedgerow", 0.0095, "#22405f", "Black", squeeze=0.9); s.text(x, y + 0.052, "DRY GIN", 0.0072, "#22405f", "Bold"); s.text(x, y + 0.016, "750 mL", 0.0045, "#22405f", "Bold")
    x, y = base(2, "#23384c"); frame(x, y, "#d9b36a", 0.0008); s.poly([(x - 0.030, y + 0.045), (x - 0.012, y + 0.072), (x - 0.002, y + 0.058), (x + 0.010, y + 0.078), (x + 0.032, y + 0.045)], "#d9b36a"); s.text(x, y + 0.0360, "Harbor Lantern", 0.0092, "#f0e2c2", "Black", squeeze=0.85); s.text(x, y + 0.0255, "DARK RUM", 0.0068, "#d9b36a", "Bold"); s.text(x, y + 0.0155, "750 mL", 0.0043, "#f0e2c2", "Bold")
    x, y = base(3, "#f6efdc"); s.disk(x, y + 0.062, 0.020, "#e58a2c"); [s.poly([(x, y + 0.062), (x + 0.032 * math.cos(a), y + 0.062 + 0.032 * math.sin(a)), (x + 0.032 * math.cos(a + 0.16), y + 0.062 + 0.032 * math.sin(a + 0.16))], "#e58a2c") for a in np.arange(0, 6.28, 0.45)]; s.disk(x, y + 0.062, 0.0165, "#f3b24c"); s.rect(x - 0.05, y + 0.0, 0.1, 0.043, "#f6efdc"); s.text(x, y + 0.0345, "Dos Gansos", 0.0125, "#2f5f4a", "Black", squeeze=0.88); s.text(x, y + 0.0235, "TEQUILA REPOSADO", 0.0052, "#2f5f4a", "Bold"); s.text(x, y + 0.0145, "750 mL", 0.0043, "#2f5f4a", "Bold")
    x, y = base(4, "#7b1f2c"); frame(x, y, "#e8cf9a", 0.0008); s.text(x, y + 0.064, "Carlotta", 0.0165, "#f2e4c4", "Black", slant=0.2, squeeze=0.85); s.text(x, y + 0.044, "SWEET VERMOUTH", 0.0062, "#e8cf9a", "Bold"); s.disk(x, y + 0.028, 0.0065, "#e8cf9a"); s.disk(x, y + 0.028, 0.0048, "#7b1f2c")
    x, y = base(5, "#fbf3e2"); s.slice_(x, y + 0.063, 0.021, "#d9660c", "#fff1cf", "#f39a2b", 10, 0.2); s.text(x, y + 0.0320, "Orangerie", 0.0118, "#8c3b0c", "Black", squeeze=0.9); s.text(x, y + 0.0205, "ORANGE SODA", 0.0066, "#8c3b0c", "Bold")
    x, y = base(6, "#ffffff"); s.disk(x - 0.010, y + 0.062, 0.0115, "#b3122a"); s.disk(x + 0.012, y + 0.058, 0.0115, "#c91a34"); s.poly([(x - 0.010, y + 0.072), (x + 0.004, y + 0.090), (x + 0.0055, y + 0.089), (x - 0.008, y + 0.071)], "#4c7a35"); s.text(x, y + 0.0350, "Grenadine", 0.0128, "#8e1226", "Black", squeeze=0.88); s.text(x, y + 0.0225, "POMEGRANATE SYRUP", 0.0050, "#8e1226", "Bold")
    x, y = base(7, "#2f6b46"); s.rect(x - 0.05, y + 0.036, 0.1, 0.034, "#f4ecd2"); s.text(x, y + 0.0570, "GINGER", 0.0150, "#2f6b46", "Black"); s.text(x, y + 0.0435, "ALE", 0.0095, "#c07a1c", "Black"); s.text(x, y + 0.082, "Spring Hill", 0.0080, "#f4ecd2", "Bold", slant=0.15); s.text(x, y + 0.0180, "extra bubbly  ·  1 L", 0.0050, "#f4ecd2", "Bold")
    a = arr(s.done()); save("label-bar", {"color": "#ffffff", "roughness": 0.5, "roughness_range": [0.4, 0.62], "size_m": [A, A / 2], "texels_per_m": 5120, "about": "Labels for the bottles of the bar, made-up names"}, color=a, roughness=0.5 + 0.08 * noise((512, 512), 20, 20, 5))


def packages():
    """Labels of what a cookout needs. Places: assets/cookout-kit/kit.py."""
    s = Sheet(A, A, 2048, "#f4efe2")
    # buns, 0.20 x 0.12, at 0, 0
    s.rect(0, 0, 0.20, 0.12, "#f7d98a"); s.rect(0, 0, 0.20, 0.030, "#b8431c"); s.rect(0, 0.108, 0.20, 0.012, "#b8431c"); s.text(0.10, 0.083, "Butterfield's", 0.0150, "#b8431c", "Bold", slant=0.15); s.text(0.10, 0.056, "BURGER BUNS", 0.0215, "#7a2a10", "Black", squeeze=0.9); s.text(0.10, 0.015, "soft and golden  ·  4 rolls", 0.0085, "#fff3d0", "Bold")
    # cheese, 0.10 x 0.10, at 0.20, 0
    s.rect(0.20, 0, 0.10, 0.10, "#f2a62b"); s.rect(0.20, 0.030, 0.10, 0.044, "#1f4a86"); s.text(0.25, 0.060, "American", 0.0145, "#ffffff", "Black"); s.text(0.25, 0.042, "SLICES", 0.0125, "#ffd873", "Black"); s.text(0.25, 0.086, "Maple Barn", 0.0098, "#7a3a08", "Bold", slant=0.15); s.text(0.25, 0.015, "10 slices  ·  8 oz", 0.0066, "#7a3a08", "Bold")
    # patties, 0.10 x 0.10, at 0.30, 0
    s.rect(0.30, 0, 0.10, 0.10, "#2b2b29"); s.rect(0.304, 0.004, 0.092, 0.092, None, line="#e6d9bb", lw=0.0008); s.text(0.35, 0.074, "Four Corners", 0.0098, "#e6d9bb", "Bold", slant=0.12); s.text(0.35, 0.053, "BEEF", 0.0190, "#ffffff", "Black"); s.text(0.35, 0.034, "PATTIES", 0.0150, "#ffffff", "Black"); s.text(0.35, 0.016, "4 patties  ·  1 lb", 0.0068, "#e6d9bb", "Bold")
    # marshmallows, 0.18 x 0.12, at 0, 0.13
    s.rect(0, 0.13, 0.18, 0.12, "#5aa7d6"); r = random.Random(3)
    for _ in range(16): x, y = r.uniform(0.010, 0.170), r.uniform(0.138, 0.165); s.rect(x - 0.008, y - 0.006, 0.016, 0.013, "#ffffff", r=0.003); s.rect(x - 0.008, y - 0.006, 0.016, 0.004, "#dfeaf2", r=0.002)
    s.text(0.09, 0.222, "Cloud Camp", 0.0140, "#ffffff", "Bold", slant=0.15); s.text(0.09, 0.193, "MARSHMALLOWS", 0.0185, "#ffffff", "Black", stroke=0.0008, sc="#24608c", squeeze=0.85)
    # graham crackers, 0.20 x 0.13, at 0.19, 0.13. The side of the box: 0.20 x 0.045 at 0.19, 0.265
    s.rect(0.19, 0.13, 0.20, 0.13, "#8c2f1b"); s.disk(0.29, 0.200, 0.075, "#a8402a", 0.048); s.text(0.29, 0.226, "Wheatfield", 0.0145, "#f6dfae", "Bold", slant=0.15); s.text(0.29, 0.202, "GRAHAM", 0.0245, "#ffffff", "Black"); s.text(0.29, 0.177, "CRACKERS", 0.0190, "#f6dfae", "Black"); s.text(0.29, 0.144, "honey  ·  14 oz", 0.0075, "#f6dfae", "Bold")
    s.rect(0.19, 0.265, 0.20, 0.045, "#8c2f1b"); s.text(0.29, 0.2875, "Wheatfield GRAHAM CRACKERS", 0.0095, "#f6dfae", "Black")
    # chocolate, 0.15 x 0.062, at 0, 0.265
    s.rect(0, 0.265, 0.15, 0.062, "#5b2c1a"); s.rect(0, 0.268, 0.15, 0.002, "#e2b96a"); s.rect(0, 0.322, 0.15, 0.002, "#e2b96a"); s.text(0.075, 0.300, "MILK CHOCOLATE", 0.0118, "#f3dfb2", "Black", squeeze=0.95); s.text(0.075, 0.281, "Birchwood & Daughters", 0.0068, "#e2b96a", "Bold", slant=0.12)
    a = arr(s.done()); save("label-cookout", {"color": "#ffffff", "roughness": 0.4, "roughness_range": [0.3, 0.5], "size_m": [A, A], "texels_per_m": 5120, "about": "Labels of buns, cheese, patties, marshmallows, graham crackers, and chocolate, made-up names"}, color=a, roughness=0.5 + 0.08 * noise((512, 512), 20, 20, 6))


def foods():
    S = (512, 512); one = {"size_m": [0.1, 0.1], "texels_per_m": 5120}
    # bread: v runs from the pale underside to the brown top
    v = np.linspace(1, 0, 512)[:, None] * np.ones(S); v = v + 0.05 * noise(S, 40, 14, 1) + 0.012 * noise(S, 4, 4, 2); t = np.clip((v - 0.12) / 0.55, 0, 1)[..., None]; d = np.clip((v - 0.72) / 0.28, 0, 1)[..., None]
    c = rgb("#e8c98f") * (1 - t) + rgb("#c67f35") * t; c = c * (1 - d) + rgb("#9c541c") * d; save("food-bun-crust", {"color": "#ffffff", "roughness": 0.42, "roughness_range": [0.32, 0.6], "normal_strength": 0.3, "size_m": [1, 1], "texels_per_m": 2048, "about": "Burger bun, uv once around, v from the underside to the top"}, color=c * (1 + 0.02 * noise(S, 3, 3, 3))[..., None], roughness=0.45 + 0.1 * noise(S, 20, 20, 4), normal=normal(noise(S, 9, 9, 5) + 0.3 * noise(S, 2, 2, 6), 0.25))
    h = noise(S, 5, 5, 7) + 0.8 * noise(S, 2.2, 2.2, 8); pit = np.clip(h - 0.9, 0, 1.2)[..., None]; c = rgb("#efd7a4") * (1 - 0.35 * pit) + 0.02 * noise(S, 30, 30, 9)[..., None]; toast = np.clip(0.25 * noise(S, 26, 26, 10) + 0.25, 0, 0.7)[..., None]; c = c * (1 - toast) + rgb("#c98b45") * toast; save("food-bun-crumb", {"color": "#ffffff", "roughness": 0.85, "normal_strength": 0.7, **one, "about": "Toasted cut side of a bun"}, color=c, normal=normal(-np.clip(h, 0, 2), 0.7), roughness=0.85 + 0.05 * noise(S, 9, 9, 11))
    g = noise(S, 7, 5, 12) + 0.7 * noise(S, 3, 3, 13); n = normal(g + 0.4 * noise(S, 1.4, 1.4, 14), 0.7)
    fat = np.clip(noise(S, 4, 3, 15) - 1.3, 0, 1)[..., None]; c = rgb("#a83c38") * (1 + 0.10 * g[..., None]); save("food-patty-raw", {"color": "#ffffff", "roughness": 0.45, "roughness_range": [0.3, 0.6], "normal_strength": 0.8, **one, "about": "Raw ground beef"}, color=c * (1 - fat) + rgb("#dfb0a4") * fat, normal=n, roughness=0.5 + 0.12 * noise(S, 6, 6, 16))
    for mid, a, b, w in (("food-patty-cooked", "#6b3f27", "#3a2014", 0.05), ("food-patty-burnt", "#241a15", "#0e0b0a", 0.03)):
        k = np.clip(0.5 + 0.3 * g, 0, 1)[..., None]; save(mid, {"color": "#ffffff", "roughness": 0.4, "roughness_range": [0.28, 0.62], "normal_strength": 0.9, **one, "about": "Grilled ground beef"}, color=(rgb(b) * (1 - k) + rgb(a) * k) * (1 + w * noise(S, 2, 2, 17))[..., None], normal=n, roughness=0.5 + 0.15 * noise(S, 7, 7, 18))
    skin = 0.5 * noise(S, 22, 22, 19) + 0.3 * noise(S, 6, 6, 20)
    for mid, a, b, most, about in (("food-marshmallow", "#f7f4ee", "#f1ece2", 0.5, "Fresh marshmallow"), ("food-marshmallow-light", "#f3e6cc", "#d9a862", 0.55, "Marshmallow that starts to brown"), ("food-marshmallow-golden", "#dba45a", "#a8652a", 0.7, "Golden brown marshmallow"), ("food-marshmallow-burnt", "#3a2417", "#120d0a", 0.8, "Burnt marshmallow")):
        k = np.clip(most * (0.6 + 0.9 * skin), 0, 1)[..., None]; save(mid, {"color": "#ffffff", "roughness": 0.7, "roughness_range": [0.5, 0.85], "normal_strength": 0.4, "size_m": [0.12, 0.12], "texels_per_m": 4266, "about": about}, color=rgb(a) * (1 - k) + rgb(b) * k, roughness=0.6 + 0.12 * noise(S, 12, 12, 21), normal=normal(noise(S, 7, 7, 22) + 0.4 * noise(S, 2, 2, 23), 0.25 if "burnt" not in mid else 0.7))
    y, x = np.mgrid[0:512, 0:512] / 512; dot = np.zeros(S)
    for i in range(6):
        for j in range(6): dot += np.exp(-(((x - (i + 0.5) / 6) ** 2 + (y - (j + 0.5) / 6) ** 2) / 0.0085 ** 2))
    f = 0.06 * noise(S, 3, 2, 24) + 0.05 * noise(S, 30, 30, 25); c = rgb("#b9793a") * (1 + f - 0.45 * np.clip(dot, 0, 1))[..., None]; save("food-graham", {"color": "#ffffff", "roughness": 0.8, "normal_strength": 0.8, "size_m": [0.066, 0.066], "texels_per_m": 7757, "about": "Graham cracker, one square"}, color=c, normal=normal(noise(S, 2, 2, 26) * 0.5 - 6 * dot, 0.4), roughness=0.82 + 0.05 * noise(S, 8, 8, 27))
    for mid, spec in {"food-chocolate": {"color": "#3d2013", "roughness": 0.32, "about": "Milk chocolate"}, "food-cheese-american": {"color": "#eea32c", "roughness": 0.33, "about": "Sliced American cheese"}, "drink-amber": {"color": "#a4530f", "roughness": 0.05, "about": "Whiskey seen through a bottle"}, "drink-dark-red": {"color": "#4a0c12", "roughness": 0.05, "about": "Sweet vermouth or grenadine seen through a bottle"}, "drink-dark-brown": {"color": "#2a1006", "roughness": 0.05, "about": "Dark rum seen through a bottle"}, "drink-gold": {"color": "#c99a3e", "roughness": 0.05, "about": "Tequila or ginger ale seen through a bottle"},
                      "liquid-amber": {"kind": "glass", "color": "#d98a35", "roughness": 0.05, "milky": 0.45, "about": "Ginger ale with whiskey in a glass. Light takes on the color"}, "liquid-lime": {"kind": "glass", "color": "#dbe8b4", "roughness": 0.05, "milky": 0.5, "about": "Lime and soda in a glass"}, "liquid-orange": {"kind": "glass", "color": "#f0891c", "roughness": 0.05, "milky": 0.85, "about": "Orange juice and soda in a glass"}, "liquid-red": {"kind": "glass", "color": "#cc1f22", "roughness": 0.05, "milky": 0.6, "about": "Grenadine at the bottom of a glass"}, "ember-gas": {"kind": "emissive", "color": "#2a1a14", "roughness": 0.9, "about": "Glowing embers under gas logs"}, "food-cherry": {"color": "#8f0f1c", "roughness": 0.12, "about": "Cocktail cherry"}}.items(): save(mid, spec)


if __name__ == "__main__":
    for f in sys.argv[1:] or ["bottles", "packages", "foods"]: globals()[f]()
