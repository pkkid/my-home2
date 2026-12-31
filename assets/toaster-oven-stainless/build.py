"""Countertop toaster oven: brushed steel box, glass door with a bar handle over a steel strip, a control foot that bulges forward, and a fan housing on the right."""
from appliance import *


def build():
    a, b = -0.200, 0.158; F, B = -0.155, 0.180; o = lambda d, y, r=0.020: (a + d, b - d, 0.078 + d, 0.270 - d, r, y); i = lambda d, y, r=0.010: (a + 0.022 + d, b - 0.022 - d, 0.096 + d, 0.249 - d, r, y); DARK = "metal-black"
    P = [loft("shell", [o(0.004, B), o(0.0012, B - 0.0012), o(0, B - 0.004), o(0, F + 0.004), o(0.0012, F + 0.0012), o(0.004, F), i(0, F), i(0.001, F + 0.004), i(0.004, B - 0.03)], [STEEL, DARK], mats=[0, 0, 0, 0, 0, 0, 1, 1, 0, 1])]
    # foot with the controls: leans forward and is rounded all over
    f = lambda d, z, y0: (a - 0.0 + d, b - d, y0 + d, B - 0.004 - d, (0.030, 0.030, 0.012, 0.012), z)
    P.append(loft("foot", [f(0.006, 0.0095, -0.172), f(0.0018, 0.0115, -0.176), f(0, 0.017, -0.180), f(0, 0.030, -0.1795), f(0.0002, 0.062, -0.168), f(0.0015, 0.072, -0.163), f(0.006, 0.078, -0.157)], STEEL, plane="xy", k=6))
    for x in (a + 0.04, b - 0.04): P += [turn("pad", [(0.012, 0), (0.013, 0.002), (0.011, 0.010)], "rubber-black", (x, y, 0), segments=14) for y in (-0.135, 0.14)]
    lean = math.atan2(0.0115, 0.032); c = Vector(((a + b) / 2 - 0.004, -0.17435 - 0.0006, 0.0465)); P.append(marks("toaster-oven", *c, 0.268, 0.0285, lean=lean))
    # inside: rack and heating rods
    P += rack(a + 0.028, b - 0.028, F + 0.015, B - 0.045, 0.160, CHROME, bars=13, r=0.0012, frame=0.0019); P.append(wire("grip", rounded([(a + 0.034, F + 0.012, 0.158), (a + 0.040, F + 0.011, 0.170), (a + 0.056, F + 0.011, 0.170), (a + 0.062, F + 0.011, 0.158), (b - 0.062, F + 0.011, 0.158), (b - 0.056, F + 0.011, 0.170), (b - 0.040, F + 0.011, 0.170), (b - 0.034, F + 0.012, 0.158)], 0.005, 3), 0.0019, CHROME))
    for z in (0.110, 0.238): P += [wire("rod", [(a + 0.026, y, z), (b - 0.026, y, z)], 0.0038, "stoneware-light", n=8) for y in (-0.06, 0.06)]
    # fan housing on the right side
    h = lambda d, x: (-0.085 + d, 0.105 - d, 0.070 + d, 0.232 - d, 0.045 - d * 0.5, x); P.append(loft("housing", [h(0, b - 0.002), h(0, b + 0.024), h(0.003, b + 0.033), h(0.010, b + 0.0395), h(0.020, b + 0.042)], STEEL, plane="yz", k=8, hard=False, angle=40, caps=(False, True)))
    for q in range(6): P.append(solid("slot", -0.045 + q * 0.0215, -0.045 + q * 0.0215 + 0.012, 0.255 + 0.0135, 0.255 + 0.0152, 0, 0.001, "rubber-black", plane="xz")) if False else None
    for q in range(9): P.append(solid("vent", 0.02 + 0.012 * q, 0.026 + 0.012 * q, 0.198, 0.232, b - 0.0004, b + 0.0003, "rubber-black", r=0.002, e=0.0002, plane="yz", k=1)) if q > 6 else None
    # Door
    x0, x1, z0, z1 = a + 0.017, b - 0.017, 0.091, 0.2545; y0, y1 = F - 0.0135, F - 0.0015; d = lambda e, y, r=0.005: (x0 + e, x1 - e, z0 + e, z1 - e, r, y); g = lambda e, y: (x0 + 0.010 + e, x1 - 0.010 - e, z0 + 0.030 + e, z1 - 0.012 - e, 0.003, y)
    D = [loft("door", [g(0, y1), d(0.001, y1), d(0, y1 - 0.001), d(0, y0 + 0.002), d(0.0006, y0 + 0.0006), d(0.002, y0), g(0, y0), g(0, y1)], [STEEL, "plastic-black-satin"], mats=[1, 0, 0, 0, 0, 0, 1, 0, 0], caps=(False, False))]
    hz, hy = z1 - 0.020, y0 - 0.026; D.append(tube("bar", [Vector((x0 + 0.030, hy, hz)), Vector(((x0 + x1) / 2, hy, hz)), Vector((x1 - 0.030, hy, hz))], [0.0072] * 3, STEEL, segments=18))
    for x, s in ((x0 + 0.030, 1), (x1 - 0.030, -1)): D.append(turn("end", [(0.0, -0.014), (0.0082, -0.0135), (0.0094, -0.011), (0.0094, 0.011), (0.0082, 0.013), (0.0072, 0.0132)], STEEL, (x, hy, hz), "x" if s > 0 else "-x", 20)); D.append(solid("post", x - 0.007 - 0.004 * s, x + 0.007 - 0.004 * s, hz - 0.0065, hz + 0.0065, y0 + 0.0005, hy, STEEL, r=0.004, e=0.001, ends=(False, False)))
    together("oven", P); hinge = ((x0 + x1) / 2, y1 - 0.004, z0 + 0.004); pivot(together("door", D), hinge); g = pane(x0 + 0.0095, x1 - 0.0095, z0 + 0.0295, z1 - 0.0115, y0 + 0.002); g.name = "door-glass"; pivot(g, hinge, "glass")
