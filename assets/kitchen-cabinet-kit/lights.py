"""The black lamps with clear glass cylinders and filament bulbs. The ceiling is at height 0."""
from bl.common import *
from tablekit import *
B = "metal-black-powder"


def bulb(at, up=True, k=0.0):
    """A long filament bulb. at: where the glass leaves the socket. Returns (glass, stem, filaments)."""
    s = 1 if up else -1; x, y, z = at; T = lambda o: place(o, (x, y, z), None if up else (0, 0, -1))
    g = T(lathe("envelope", [(0.0128, -0.004), (0.0132, 0.004)] + smooth_line([(0.0140, 0.010), (0.0190, 0.028), (0.0262, 0.050), (0.0305, 0.070), (0.0285, 0.088), (0.0170, 0.104), (0.0060, 0.1095)], 16) + [(0, 0.1125)], "glass-clear", segments=24, role="glass"))
    c = T(lathe("cap", [(0.0133, -0.006), (0.0133, 0.0045), (0.0060, 0.0060), (0.0042, 0.0140), (0.0020, 0.0200), (0.0020, 0.0700), (0, 0.0720)], "metal-brass", segments=12, role="dynamic")); f = []
    for j in range(6): q = math.tau * j / 6 + k; a, b = math.cos(q), math.sin(q); f.append(rod("filament", [(x + 0.0046 * a, y + 0.0046 * b, z + s * 0.024), (x + 0.0110 * a, y + 0.0110 * b, z + s * 0.070)], 0.0012, "bulb-warm", 6, role="light"))
    return g, c, f


def cylinder(at, r, h, up=True, disc=True):
    """The glass: a tube with a flat end around the socket. h away from it, open at the far end."""
    p = [(0.0215, 0), (r - 0.0025, 0), (r - 0.0005, 0.0015), (r, 0.0040), (r, h - 0.001), (r - 0.0012, h), (r - 0.0026, h - 0.001), (r - 0.0026, 0.0055), (r - 0.0045, 0.0030), (0.0215, 0.0030), (0.0215, 0)]
    return place(lathe("cylinder", p, "glass-clear", segments=48, role="glass"), at, None if up else (0, 0, -1))


def finish_lamp(metal, glass, stems, filaments, envelopes):
    fuse("frame", metal); fuse("glass", glass); fuse("bulb-glass", envelopes); fuse("bulb-stems", stems); fuse("bulbs", filaments)["role"] = "light"


def pendant(drop, r, h):
    """drop: from the ceiling to the lower edge of the glass."""
    top = -drop + h; m = [lathe("canopy", [(0, -0.024), (0.055, -0.024), (0.0605, -0.022), (0.062, -0.017), (0.062, 0), (0, 0)], B, segments=48), rod("cord", [(0, 0, -0.022), (0, 0, top + 0.085)], 0.0028, "rubber-black", 10)]
    m.append(lathe("socket", [(0, top + 0.098), (0.0050, top + 0.098), (0.0070, top + 0.088), (0.0070, top + 0.074), (0.0225, top + 0.071), (0.0240, top + 0.068), (0.0240, top + 0.012), (0.0290, top + 0.010), (0.0290, top + 0.0032), (0.0215, top + 0.003), (0.0215, top - 0.020), (0.0195, top - 0.030), (0.0150, top - 0.0305), (0.0145, top - 0.022), (0, top - 0.022)], B, segments=32))
    g, c, f = bulb((0, 0, top - 0.029), False); finish_lamp(m, [cylinder((0, 0, top), r, h, False)], [c], f, [g])


def wheel():
    """The dinette lamp: a flat hoop with six lights, held by three rods from a hub that hangs on a chain."""
    R, z = 0.315, -0.735; m = [lathe("canopy", [(0, -0.026), (0.058, -0.026), (0.0645, -0.023), (0.066, -0.017), (0.066, 0), (0, 0)], B, segments=48)]
    m.append(lathe("hoop", [(R - 0.006, z), (R + 0.006, z), (R + 0.0068, z + 0.001), (R + 0.0068, z + 0.027), (R + 0.006, z + 0.028), (R - 0.006, z + 0.028), (R - 0.0068, z + 0.027), (R - 0.0068, z + 0.001), (R - 0.006, z)], B, segments=96)); hub = -0.300
    m.append(lathe("hub", [(0, hub + 0.060), (0.0060, hub + 0.060), (0.0085, hub + 0.050), (0.0085, hub + 0.030), (0.0500, hub + 0.026), (0.0540, hub + 0.022), (0.0540, hub - 0.004), (0.0500, hub - 0.008), (0.0200, hub - 0.010), (0.0200, hub - 0.085), (0.0170, hub - 0.090), (0, hub - 0.090)], B, segments=40))
    n = 9; top, low = -0.024, hub + 0.055; step = (top - low) / n
    for k in range(n):
        c = low + step * (k + 0.5); L = []
        for i in range(14): a = math.tau * i / 14; u, v = 0.0085 * math.cos(a), (step / 2 + 0.003) * math.sin(a); L.append((u, 0, c + v) if k % 2 else (0, u, c + v))
        m.append(rod("link", L, 0.0019, B, 6, closed=True))
    m.append(rod("cord", [(0.002, 0.002, -0.02), (-0.003, 0.003, -0.12), (0.002, -0.002, low)], 0.0022, "rubber-black", 6))
    for k in range(3):
        a = math.tau * (k + 0.25) / 3; d = Vector((math.cos(a), math.sin(a), 0)); m.append(rod("arm", bend_([d * 0.046 + Vector((0, 0, hub + 0.006)), d * 0.050 + Vector((0, 0, hub - 0.05)), d * 0.075 + Vector((0, 0, hub - 0.13)), d * (R - 0.045) + Vector((0, 0, z + 0.070)), d * (R - 0.004) + Vector((0, 0, z + 0.020))]), 0.0062, B, 12))
    G, E, S, F = [], [], [], []
    for k in range(6):
        a = math.tau * k / 6; x, y = R * math.cos(a), R * math.sin(a); b = z + 0.028
        m.append(place(lathe("cup", [(0, b - 0.001), (0.0060, b - 0.001), (0.0060, b + 0.016), (0.0185, b + 0.018), (0.0185, b + 0.040), (0.0300, b + 0.043), (0.0310, b + 0.050), (0.0215, b + 0.0515), (0.0215, b + 0.074), (0.0195, b + 0.079), (0.0150, b + 0.0795), (0.0145, b + 0.070), (0, b + 0.070)], B, segments=24), (x, y, 0))); G.append(cylinder((x, y, b + 0.0505), 0.050, 0.150)); g, c, f = bulb((x, y, b + 0.078), True, k * 0.3); E.append(g); S.append(c); F += f
    finish_lamp(m, G, S, F, E)


def bend_(p): return [tuple(q) for q in smooth_line([tuple(v) for v in p], 18)]
