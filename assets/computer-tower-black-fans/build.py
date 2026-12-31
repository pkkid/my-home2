"""Black computer tower: gloss panel on top, a silver line, and three pale fans behind smoked glass. Lights off."""
from kidkit import *


def fan(at, r):
    x, y, z = at; k, p = "plastic-black-matte", []
    ring = rod("ring", [(x + r * math.cos(a), y, z + r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 33)[:-1]], 0.0042, "acrylic-white", 6, closed=True); p.append(ring)
    for i in range(9):
        a = 2 * math.pi * i / 9; R = []
        for t in np.linspace(0, 1, 5):
            q = 0.017 + (r - 0.0235) * t; b = a + 0.55 * t * t; c = 0.21 + 0.10 * t; u = [(math.cos(b + e * c) * q, (0.006 if e else 0) * (1 - 2 * (e < 0)) - 0.0015, math.sin(b + e * c) * q) for e in (-1, 0, 1)]; R.append([(x + m[0], y + m[1] * 0.9, z + m[2]) for m in u])
        p.append(sheet("blade", R, "plastic-white", thick=0.0012))
    h = turned("hub", [(0, 0), (0.0185, 0), (0.0195, 0.002), (0.0195, 0.012), (0, 0.012)], "plastic-white", 24); place(h, (x, y + 0.008, z), (0, -1, 0)); p.append(h); c = turned("cap", [(0, 0), (0.0135, 0), (0.0125, 0.0008), (0, 0.001)], "plastic-silver-gray", 20); place(c, (x, y - 0.0042, z), (0, -1, 0)); p.append(c); return p


def build():
    W, D, H = 0.105, 0.225, 0.46; k, g, m = "metal-black-powder", "plastic-black-gloss", "plastic-black-matte"; parts = []; z0, zs = 0.022, 0.328; f = -D + 0.014
    parts += [box("side", (-W, f, z0), (-W + 0.0016, D - 0.002, H - 0.004), k, 0.0005), box("side", (W - 0.0016, f, z0), (W, D - 0.002, H - 0.004), k, 0.0005), box("top", (-W + 0.001, f, H - 0.010), (W - 0.001, D - 0.002, H), k, 0.002), box("floor", (-W + 0.001, f, z0), (W - 0.001, D - 0.002, z0 + 0.004), k, 0.0005), box("back", (-W + 0.001, D - 0.004, z0), (W - 0.001, D - 0.002, H - 0.004), k, 0.0005)]
    parts += [box("head", (-W, -D, zs + 0.004), (W, f + 0.004, H), g, 0.0035), box("line", (-W + 0.001, -D + 0.0008, zs - 0.004), (W - 0.001, f + 0.003, zs + 0.004), "metal-silver-satin", 0.0010), box("wall", (-W + 0.0016, f + 0.036, z0 + 0.004), (W - 0.0016, f + 0.038, zs), m, 0)]
    for x0, x1, a, b in ((-W, -W + 0.012, z0, zs - 0.004), (W - 0.012, W, z0, zs - 0.004), (-W + 0.012, W - 0.012, z0, z0 + 0.010), (-W + 0.012, W - 0.012, zs - 0.010, zs - 0.004)): parts.append(box("frame", (x0, -D + 0.001, a), (x1, f + 0.036, b), m, 0.0010))
    for i in range(3): parts += fan((0, f + 0.016, z0 + 0.0585 + 0.0975 * i), 0.0465)
    for z in np.linspace(z0 + 0.030, zs - 0.030, 12): parts.append(box("mesh", (-W + 0.012, -D + 0.0075, z - 0.0006), (W - 0.012, -D + 0.0085, z + 0.0006), m, 0))
    for x in np.linspace(-0.078, 0.078, 11): parts.append(box("mesh", (x - 0.0006, -D + 0.0078, z0 + 0.010), (x + 0.0006, -D + 0.0088, zs - 0.010), m, 0))
    for x, y in ((-0.075, -0.18), (0.075, -0.18), (-0.075, 0.18), (0.075, 0.18)): parts.append(box("foot", (x - 0.016, y - 0.024, 0), (x + 0.016, y + 0.024, z0 + 0.001), "rubber-black", 0.003))
    b = turned("button", [(0, 0), (0.0085, 0), (0.0085, 0.0012), (0.0075, 0.0018), (0, 0.0014)], "metal-silver-satin", 24); place(b, (0.070, -D + 0.035, H), (0, 0, 1)); parts.append(b)
    for x in (0.028, 0.044): parts.append(box("socket", (x - 0.0058, -D + 0.031, H - 0.0004), (x + 0.0058, -D + 0.0360, H + 0.0003), "rubber-black", 0))
    for i in range(9): parts.append(box("vent", (-0.080, -0.10 + 0.032 * i, H - 0.0004), (0.080, -0.084 + 0.032 * i, H + 0.0003), "rubber-black", 0))
    for z in (0.09, 0.25, 0.41):
        for s in (-1, 1): parts += screw((s * (W - 0.010), D - 0.002, z), (0, 1, 0), 0.004, "metal-nickel")
    for i in range(7): parts.append(box("slot", (-0.030, D - 0.0024, 0.055 + 0.018 * i), (0.075, D - 0.0012, 0.066 + 0.018 * i), "metal-silver-satin", 0))
    parts.append(box("ports", (-0.092, D - 0.0024, 0.215), (-0.048, D - 0.0008, 0.375), "metal-silver-satin", 0)); fuse("tower", parts); pane("glass", [(-W + 0.004, -D + 0.0002, z0 + 0.002), (W - 0.004, -D + 0.0002, z0 + 0.002), (W - 0.004, -D + 0.0002, zs - 0.006), (-W + 0.004, -D + 0.0002, zs - 0.006)], "glass-clear")
