"""The motor unit of a garage door opener with its hangers. The rail is another asset, garage-opener-rail: it runs into the black cover on top,
at x = 0 and 0.160 above the underside. The hangers end 0.270 above the underside, at the ceiling. Front (-Y) faces the door."""
from garagekit import *


def ring(x, z0, z1, y, c=0.030, top=0.010, n=4):
    """Cross-section of the housing: wide chamfers below, small round corners on top."""
    pts = [(-x + c * 1.35, z0), (x - c * 1.35, z0), (x, z0 + c * 1.5), (x, z1 - top), (x - top, z1), (-x + top, z1), (-x, z1 - top), (-x, z0 + c * 1.5)]; return [V((u, y, v)) for u, v in soften(pts, 0.012, n)]


def build():
    p = []; H = 0.160; lens = loft([ring(*q) for q in ((0.092, 0.047, 0.128, -0.2250, 0.022), (0.112, 0.034, 0.139, -0.2225, 0.026), (0.126, 0.024, 0.147, -0.2160, 0.028), (0.137, 0.014, 0.153, -0.2020, 0.030), (0.144, 0.006, 0.157, -0.1780, 0.031), (0.148, 0.0015, 0.159, -0.1300, 0.032), (0.149, 0.0005, 0.1595, -0.0100, 0.032))], "lens-opener-light", 60, caps=(True, False)); fuse("lens", [lens], "light")
    p.append(loft([ring(*q) for q in ((0.1470, 0.003, 0.1575, -0.0120, 0.032), (0.1500, 0.0, H, -0.0100, 0.032), (0.1500, 0.0, H, -0.0070, 0.032), (0.1500, 0.0, H, 0.1950, 0.032), (0.1480, 0.002, 0.1590, 0.2040, 0.032), (0.1380, 0.012, 0.1520, 0.2110, 0.030))], "plastic-black-satin", 40, caps=(False, True)))
    # below: a gray plate in a raised frame, and a blank label on each side
    p += [plate(rrect(-0.0930, 0.0060, 0.0930, 0.1900, 0.010, 4), 0.0022, "plastic-black-satin", 0.0009, "xy", -0.0012, holes=[rrect(-0.0845, 0.0145, 0.0845, 0.1815, 0.006, 4)[::-1]], role="dynamic"), box("plate", (-0.0846, 0.0144, -0.0004), (0.0846, 0.1816, 0.0010), "plastic-gray-tool", bevel=0.0002, role="dynamic")]
    p += [plate(rrect(0.030, 0.098, 0.140, 0.124, 0.003, 3), 0.0010, "metal-silver-satin", 0.0003, "yz", s * 0.1500 - (0.0004 if s > 0 else 0.0006), role="dynamic") for s in (-1, 1)]
    for k in range(9): z = 0.052 + k * 0.0095; p.append(box("vent", (-0.085, 0.2095, z), (0.045, 0.2118, z + 0.0042), "metal-black", bevel=0, role="dynamic"))
    p.append(plate(rrect(0.062, 0.050, 0.118, 0.128, 0.004, 3), 0.0040, "plastic-black-satin", 0.001, "xz", 0.2095, role="dynamic")); p += [turned([(0.0058, 0), (0.0058, 0.0022), (0.0048, 0.003), (0, 0.003)], (0.076 + 0.014 * k, 0.2130, 0.112), (0, 1, 0), m, 16, role="dynamic") for k, m in enumerate(("plastic-yellow-gloss", "plastic-gray-tool", "plastic-gray-tool"))]
    Z = "steel-galvanized"; B = "metal-black-powder"
    p += [plate(rrect(-0.105, -0.150, 0.105, 0.190, 0.004, 2), 0.0022, B, 0.0006, "xy", H - 0.0003), plate([(-0.030, H + 0.001), (0.030, H + 0.001), (0.030, H + 0.046), (0.024, H + 0.054), (-0.024, H + 0.054), (-0.030, H + 0.046)], 0.0020, B, 0.0005, "xz", 0.010)]
    p.append(plate([(-0.032, H + 0.002), (-0.032, H + 0.048), (-0.025, H + 0.056), (0.025, H + 0.056), (0.032, H + 0.048), (0.032, H + 0.002), (0.030, H + 0.002), (0.030, H + 0.047), (0.0242, H + 0.054), (-0.0242, H + 0.054), (-0.030, H + 0.047), (-0.030, H + 0.002)], 0.236, B, 0.0005, "xz", -0.2250))          # cover over the end of the rail and the chain wheel
    p.append(turned([(0, 0), (0.024, 0), (0.026, 0.002), (0.026, 0.010), (0.024, 0.012), (0, 0.012)], (0, -0.030, H + 0.030), (0, 0, 1), Z, 28, role="dynamic"))
    def perforated(at, u, v, L, wide, t=0.0022, step=0.0254, along=0.0127):
        """A strip of hanger steel with round holes. at: its corner, u: along, v: across."""
        n = int((L - 0.006) / step); m = Matrix((u, v, V(u).cross(V(v)))).transposed().to_4x4(); m.translation = V(at); o = plate([(0, 0), (L, 0), (L, wide), (0, wide)], t, B, 0, "xy", 0, segments=1, holes=[circle(along + k * step, wide / 2, 0.0043, 10)[::-1] for k in range(n)], role="dynamic")
        o.data.transform(m); o.data.update(); return o
    X, Y, U = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1)); W = 0.032; top = 0.270
    for y in (-0.095, 0.150):                              # one angle across the ceiling, two straps down to the plate
        p += [perforated((-0.18, y, top - 0.0022), X, Y, 0.36, W), perforated((-0.18, y + 0.0022, top - W), X, U, 0.36, W)]
        for x in (-0.092, 0.060): p.append(perforated((x, y - 0.0002, H + 0.0010), U, X, top - H - 0.004, W)); p += hexbolt((x + W / 2, y - 0.0003, top - 0.0165), (0, -1, 0), 0.0062, 0.0048, Z) ; p += hexbolt((x + W / 2, y - 0.0003, H + 0.016), (0, -1, 0), 0.0062, 0.0048, Z)
        for x in (-0.092, 0.060): p.append(plate([(x, H + 0.0015), (x + W, H + 0.0015), (x + W, H + 0.026), (x, H + 0.026)], 0.0022, B, 0.0005, "xz", y + 0.0024, role="dynamic"))
        for x in (-0.150, 0.150): p += hexbolt((x, y + 0.016, top - 0.0022), (0, 0, -1), 0.0062, 0.0046, Z)
    p.append(pipe([(0.118, 0.150, H - 0.004), (0.118, 0.150, 0.196), (0.140, 0.168, 0.235), (0.150, 0.180, 0.268)], 0.0034, "plastic-black-satin", bend=0.02, segments=8, role="dynamic"))
    fuse("unit", p, "shell")
