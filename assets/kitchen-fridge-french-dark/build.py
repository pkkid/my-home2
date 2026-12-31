"""French door refrigerator in dark stainless steel: two tall doors, water and ice in the left one, two drawers under them, all with curved bright handles. The inside is modeled.
The origin is on the floor. The back is at y 0.395, the front of the doors at -0.405, the handles reach to -0.465."""
from appliance import *
D, L, SIDE, GASKET, BAR = "steel-dark-vertical", "plastic-liner-white", "enamel-gray-textured", "plastic-silver-gray", STEEL_V
W, CASE, BACK, H, F0, F1 = 0.4545, -0.322, 0.395, 1.745, -0.330, -0.405


def panel(x0, x1, z0, z1, name="skin"):
    """The steel face of a door, with round upright edges."""
    r = lambda d, y: (x0 + d, x1 - d, z0 + d * 0.35, z1 - d * 0.35, 0.003, y)
    return loft(name, [r(0, F0 - 0.002), r(0, F1 + 0.020), r(0.0012, F1 + 0.012), r(0.0045, F1 + 0.0055), r(0.010, F1 + 0.0016), r(0.018, F1)], D, k=2, angle=50)


def inner(x0, x1, z0, z1, wall=0.052, deep=0.040):
    y = F0 + 0.0002; R = lambda a, yy, r=0.018: (x0 + a, x1 - a, z0 + a, z1 - a, r, yy)
    return [loft("liner", [R(0.0008, F0 - 0.003, 0.004), R(0.0008, y - 0.001, 0.004), R(0.002, y, 0.004), R(wall, y), R(wall + 0.004, y + 0.004), R(wall + 0.009, y + deep - 0.004), R(wall + 0.013, y + deep), R(wall + 0.020, y + deep), R(wall + 0.024, y + deep - 0.004), R(wall + 0.029, y + 0.002), R(wall + 0.038, y - 0.004)], L, caps=(False, True)),
            loft("seal", [R(0.010, y + 0.0003), R(0.011, y + 0.0055), R(0.016, y + 0.0068), R(0.022, y + 0.0055), R(0.0235, y + 0.0003)], GASKET, caps=(False, False), hard=False, angle=80)]


def tray(x0, x1, y0, y1, z, h):
    """A door bin: a white tray and a clear front."""
    r = lambda d, zz: (x0 + d, x1 - d, y0, y1 - d, (0.002, 0.002, 0.016, 0.016), zz)
    a = loft("tray", [r(0.006, z), r(0, z + 0.006), r(0, z + 0.026), r(0.003, z + 0.026), r(0.003, z + 0.007), r(0.008, z + 0.0035)], L, plane="xy", k=3); b = loft("rim", [r(0, z + h - 0.010), r(0, z + h), r(0.006, z + h), r(0.006, z + h - 0.010)], L, plane="xy", k=3, closed=True)
    c = quad("clear", [(x1 - 0.012, y1 - 0.002, z + 0.024), (x0 + 0.012, y1 - 0.002, z + 0.024), (x0 + 0.012, y1 - 0.002, z + h - 0.008), (x1 - 0.012, y1 - 0.002, z + h - 0.008)], "plastic-clear-gray", role="glass"); world_uv(c); return [a, b], c


def grip(points, w, t, up):
    s = rr(-w / 2, w / 2, -t / 2, t / 2, t * 0.45, 4); return sweep("handle", path(points, 7), s if up else [(b, a) for a, b in s], BAR if up else STEEL, up=(1, 0, 0) if up else (0, 0, 1), hard=False, angle=60)


def build():
    z0, z1 = 0.716, 1.752; Z = lambda lo, hi, y, d=0, r=0.022: (-0.405 + d, 0.405 - d, lo + d, hi - d, r, y); C = []
    for s in (-1, 1): C.append(solid("side", s * W, s * (W - 0.012), 0.022, H, CASE + 0.002, BACK, SIDE, r=0.002, e=0.0012))
    C += [solid("top", -W + 0.0118, W - 0.0118, H - 0.012, H, CASE + 0.002, BACK, SIDE, r=0.001, e=0.0012), solid("rear", -W + 0.0118, W - 0.0118, 0.03, H - 0.0118, BACK - 0.002, BACK, SIDE, r=0.001, e=0.0004)]
    f = lambda lo, hi, y=CASE: (-W + 0.0117, W - 0.0117, lo, hi, 0.001, y)
    for lo, hi, a, b, deep in ((0.700, H - 0.0118, 0.760, 1.700, 0.290), (0.400, 0.7002, 0.445, 0.680, 0.250), (0.030, 0.4002, 0.085, 0.385, 0.250)):
        C.append(loft("inside", [f(lo, hi, CASE + 0.004), f(lo, hi), Z(a, b, CASE), Z(a, b, CASE + 0.004, 0.003), Z(a, b, deep - 0.025, 0.006), Z(a, b, deep, 0.022, 0.03)], [SIDE, L], mats=[0, 0, 1, 1, 1, 0, 1], caps=(False, True)))
    C += [solid("grille", -W + 0.004, W - 0.004, 0.006, 0.052, -0.340, -0.318, "plastic-black-satin", r=0.003, e=0.0015)] + [turn("foot", [(0.02, 0), (0.021, 0.003), (0.012, 0.005), (0.012, 0.024), (0, 0.024)], "rubber-black", (x, y, 0), segments=12) for x in (-0.38, 0.38) for y in (-0.27, 0.34)]
    C += [solid("hinge", s * 0.350, s * 0.447, H - 0.0005, H + 0.025, -0.385, -0.255, SIDE, r=0.008, e=0.003) for s in (-1, 1)]
    C += [solid("duct", -0.10, 0.10, 1.10, 1.65, 0.289, 0.272, L, r=0.012, e=0.005)] + [solid("slot", x - 0.028, x + 0.028, q, q + 0.005, 0.2712, 0.2730, "plastic-charcoal-shell", r=0.002, e=0.0003, k=1) for q in (1.20, 1.212, 1.224, 1.44, 1.452, 1.464) for x in (-0.045, 0.045)]
    for s in (-1, 1): C += [solid("track", s * 0.4005, s * 0.3925, q - 0.012, q - 0.004, -0.25, 0.25, L, r=0.003, e=0.002, k=2) for q in (1.455, 1.225, 1.000)]
    together("case", C)
    l = solid("light", -0.15, 0.15, -0.20, 0.0, 1.6985, 1.6940, "bulb-warm", r=0.012, e=0.0015, plane="xy", role="light"); l["lamp"] = "inside"
    T, G = [], []
    def shelf(x0, x1, q, y0=-0.235, y1=0.250):
        r = lambda d, c: (x0 + d, x1 - d, y0 + d, y1 - d, 0.008, c); T.append(loft("frame", [r(0.0015, q - 0.013), r(0, q - 0.0115), r(0, q), r(0.010, q + 0.0012), r(0.0125, q), r(0.0125, q - 0.013)], L, plane="xy", closed=True)); T.append(solid("nose", x0 + 0.002, x1 - 0.002, q - 0.0145, q + 0.0022, y0 - 0.0045, y0 + 0.004, "metal-aluminum-satin", r=0.003, e=0.002, k=3))
        g = quad("glass", [(x0 + 0.0125, y0 + 0.0125, q - 0.0004), (x1 - 0.0125, y0 + 0.0125, q - 0.0004), (x1 - 0.0125, y1 - 0.0125, q - 0.0004), (x0 + 0.0125, y1 - 0.0125, q - 0.0004)], GLASS, role="glass"); world_uv(g); G.append(g)
    shelf(-0.391, 0.391, 1.455); shelf(-0.391, 0.391, 1.225); shelf(-0.391, 0.391, 1.000)
    for a, b in ((-0.385, -0.008), (0.008, 0.385)):             # crispers with clear fronts
        r = lambda d, q: (a + d, b - d, -0.225 + d, 0.225 - d, 0.014, q); tub = loft("tub", [r(0.012, 0.768), r(0.006, 0.773), r(0, 0.972), r(0.004, 0.972), r(0.010, 0.776), r(0.016, 0.7715)], L, plane="xy", k=3); cut(tub, (a + 0.034, -0.26, 0.800), (b - 0.034, -0.19, 0.940)); world_uv(tub)
        T += [tub, sweep("lip", [(a + 0.004, -0.227, 0.958), (b - 0.004, -0.227, 0.958)], [(0.000, -0.018), (0.004, -0.016), (0.012, 0.004), (0.012, 0.012), (0.004, 0.014), (0.0, 0.013)], L, angle=40)]; G.append(pane(a + 0.030, b - 0.030, 0.797, 0.944, -0.2175, "plastic-clear-gray"))
    together("shelves", T, "dynamic"); together("shelves-glass", G, "glass")
    zt = 1.752
    for s, side in ((-1, "left"), (1, "right")):
        x0, x1 = sorted((s * 0.0018, s * W)); skin_ = panel(x0, x1, z0, zt); P = inner(x0, x1, z0, zt); B = []
        if s < 0:                                                # the dispenser: a black panel over a niche
            u0, u1, v0, v1 = -0.352, -0.092, 0.800, 1.275; cut(skin_, (u0 + 0.006, F1 - 0.02, v0 + 0.006), (u1 - 0.006, F1 + 0.053, v1 - 0.120)); world_uv(skin_); n = lambda d, y, r=0.012: (u0 + d, u1 - d, v0 + d, v1 - 0.114 - d, r, y)
            P.append(loft("niche", [n(0.0, F1 + 0.001), n(0.0, F1 - 0.0035), n(0.0015, F1 - 0.0050), n(0.0055, F1 - 0.0050), n(0.0075, F1 - 0.003), n(0.010, F1 + 0.040, 0.02), n(0.020, F1 + 0.051, 0.03)], [D, "steel-brushed-vertical"], mats=[0, 0, 0, 0, 1, 1, 0, 1], caps=(False, True), uv=True))
            P.append(solid("panel", u0, u1, v1 - 0.116, v1, F1 + 0.002, F1 - 0.0050, GLOSS, r=0.008, e=0.0012)); m = (u0 + u1) / 2
            P += [solid("mark", m + q - 0.009, m + q + 0.009, v1 - 0.040, v1 - 0.0385, F1 - 0.0049, F1 - 0.0053, "plastic-silver-gray", r=0.0005, e=0.0001, k=1) for q in (-0.09, -0.045, 0, 0.045, 0.09)] + [solid("mark", m + q - 0.004, m + q + 0.004, v1 - 0.072, v1 - 0.064, F1 - 0.0049, F1 - 0.0053, "plastic-silver-gray", r=0.0038, e=0.0001, k=2) for q in (-0.09, -0.045, 0, 0.045, 0.09)]
            P += [solid("spout", m - 0.075, m + 0.075, v1 - 0.150, v1 - 0.113, F1 + 0.004, F1 + 0.048, "plastic-black-satin", r=0.008, e=0.003)] + [solid("lever", m + q - 0.017, m + q + 0.017, v0 + 0.13, v1 - 0.148, F1 + 0.028, F1 + 0.036, "plastic-black-satin", r=0.010, e=0.003) for q in (-0.036, 0.036)]
            P += [solid("drip", u0 + 0.012, u1 - 0.012, v0 + 0.011, v0 + 0.020, F1 - 0.001, F1 + 0.045, "plastic-charcoal-shell", r=0.003, e=0.002)] + [solid("slat", u0 + 0.03 + k * 0.0205, u0 + 0.036 + k * 0.0205, v0 + 0.0195, v0 + 0.0225, F1 + 0.004, F1 + 0.040, "plastic-black-satin", r=0.001, e=0.0005, k=1) for k in range(10)]
        hx = s * 0.046; P.append(grip([(hx, F1 + 0.004, z0 + 0.105), (hx, F1 - 0.022, z0 + 0.112), (hx, F1 - 0.036, z0 + 0.150), (hx, F1 - 0.046, z0 + 0.32), (hx, F1 - 0.050, z0 + 0.52), (hx, F1 - 0.046, z0 + 0.72), (hx, F1 - 0.036, z0 + 0.89), (hx, F1 - 0.022, z0 + 0.928), (hx, F1 + 0.004, z0 + 0.935)], 0.030, 0.015, True))
        a, b = sorted((s * 0.082, s * 0.372))
        for q, h in ((0.80, 0.095), (1.07, 0.085), (1.33, 0.080)): t, c = tray(a, b, F0 + 0.0022, F0 + 0.098, q, h); P += t; B.append(c)
        at = (s * (W - 0.018), -0.348, 1.2); pivot(together(f"door-{side}", [skin_] + P), at); pivot(together(f"bins-{side}", B, "glass"), at, "glass")
    for name, lo, hi in (("drawer-middle", 0.4075, 0.7100), ("drawer-low", 0.0580, 0.4015)):
        P = [panel(-W, W, lo, hi)] + inner(-W, W, lo, hi, 0.040, 0.012); h = hi - 0.062; P.append(grip([(-0.385, F1 + 0.004, h), (-0.378, F1 - 0.024, h), (-0.34, F1 - 0.036, h), (-0.18, F1 - 0.046, h), (0, F1 - 0.050, h), (0.18, F1 - 0.046, h), (0.34, F1 - 0.036, h), (0.378, F1 - 0.024, h), (0.385, F1 + 0.004, h)], 0.030, 0.015, False))
        r = lambda d, q: (-0.375 + d, 0.375 - d, -0.295 + d, 0.215 - d, 0.022, q); b0, b1 = lo + 0.056, hi - 0.060; P.append(loft("tub", [r(0.012, b0), r(0.007, b0 + 0.005), r(0, b1), r(0.004, b1), r(0.011, b0 + 0.008), r(0.018, b0 + 0.003)], L, plane="xy", k=4)); P += [solid("rail", s * 0.377, s * 0.389, b1 - 0.030, b1 - 0.014, F0 + 0.02, 0.215, "metal-aluminum-satin", r=0.002, e=0.001, k=1) for s in (-1, 1)] + [solid("bracket", s * 0.360, s * 0.378, b1 - 0.028, b1 - 0.018, -0.28, 0.19, L, r=0.002, e=0.001, k=1) for s in (-1, 1)]
        pivot(together(name, P), (0, F0, (lo + hi) / 2))
