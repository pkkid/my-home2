"""Built-in dishwasher: brushed steel door with a wide pocket handle and controls on the sloping top edge. The door folds down, and then two racks roll out."""
from appliance import *
flat = mark

W, F, Z0, Z1 = 0.2985, -0.300, 0.105, 0.847                            # half width, front of the door, its lower edge, and where the controls begin
IN, B0, B1, TOP = 0.272, F + 0.048, 0.262, 0.846                       # inside of the tub: half width, front, back, and ceiling
FLOOR, HINGE = 0.128, (0, F + 0.022, 0.116)
D = dict(role="dynamic")                                              # nobody bakes the inside of a closed machine


def door():
    z0, z1, w = Z0, Z1, W; px, p0, p1 = 0.243, 0.738, 0.823
    r = lambda d, y: (-w + d, w - d, z0 + d, z1 - d * 0.6, 0.0035, y); q = lambda dx, d0, d1, y, c=0.003: (-px + dx, px - dx, p0 + d0, p1 - d1, c, y)
    front = loft("door", [r(0, F + 0.040), r(0, F + 0.004), r(0.0012, F + 0.0012), r(0.004, F), q(0, 0, 0, F), q(0.0008, 0.0008, 0.0008, F + 0.001), q(0.0155, 0.0055, 0.0025, F + 0.014), q(0.0165, 0.0065, 0.0032, F + 0.017), q(0.0175, 0.0075, 0.004, F + 0.034)], [STEEL, "metal-nickel-polished", BLACK], mats=[0, 0, 0, 0, 0, 1, 1, 2, 0, 2], caps=(False, True))
    # The dark strip with the controls leans back from the top of the door.
    a, b = (F + 0.0012, z1 + 0.0008), (F + 0.040, 0.866); s = skin("controls", [[Vector((x, y, z)) for y, z in ((a[0] + 0.0015, z1 - 0.004), (a[0], a[1]), (a[0] + 0.001, a[1] + 0.002), (b[0] - 0.002, b[1]), (b[0], b[1] - 0.002), (b[0], z1 - 0.004))] for x in (-w, -w + 0.001, w - 0.001, w)], "enamel-black")
    n = Vector((0, -(b[1] - a[1]), b[0] - a[0])).normalized(); up = Vector((0, b[0] - a[0], b[1] - a[1])).normalized(); mid = Vector((0, (a[0] + 0.001 + b[0] - 0.002) / 2, (a[1] + 0.002 + b[1]) / 2)) + n * 0.00025; marks_ = []
    def put(x, h, wide, tall): c = mid + up * h; X = Vector((1, 0, 0)); marks_.append(flat("mark", [c + X * (x - wide / 2) - up * tall / 2, c + X * (x + wide / 2) - up * tall / 2, c + X * (x + wide / 2) + up * tall / 2, c + X * (x - wide / 2) + up * tall / 2], "plastic-silver-gray"))
    for i, x in enumerate((-0.14, -0.105, -0.07, -0.035, 0.06, 0.095, 0.13, 0.165, 0.215)): put(x, 0.002, 0.013 + 0.004 * ((i * 7) % 3), 0.0011); put(x, -0.0025, 0.009 + 0.003 * ((i * 5) % 2), 0.0009); put(x, 0.0085, 0.0022, 0.0022)
    # The side one sees when it is open: a steel panel with a raised edge, a soap box with a gray flap, and a round cap for rinse aid
    y = F + 0.040; m = lambda d, yy, c=0.012: (-w + d, w - d, z0 + 0.010 + d, 0.858 - d, c, yy); inner = loft("inner", [m(0.000, y - 0.003, 0.004), m(0.000, y + 0.003, 0.004), m(0.003, y + 0.005, 0.005), m(0.026, y + 0.005), m(0.030, y + 0.001), m(0.060, y - 0.001, 0.02)], STEEL, caps=(False, True))
    soap = [solid("box", -0.085, 0.030, 0.430, 0.540, y - 0.002, y + 0.0085, "plastic-silver-gray", r=0.012, e=0.003), solid("flap", -0.076, -0.004, 0.440, 0.530, y + 0.008, y + 0.0125, "plastic-white", r=0.008, e=0.002), turn("cap", [(0, 0), (0.017, 0), (0.0185, 0.0015), (0.0175, 0.0050), (0, 0.0055)], "plastic-black-satin", (0.075, y + 0.001, 0.485), "y", 28), box("grip", (0.060, y + 0.0055, 0.4835), (0.090, y + 0.0095, 0.4865), "plastic-black-satin", bevel=0.001)]
    seal = loft("seal", [(-w + 0.012, w - 0.012, 0.128, 0.848, 0.012, y + 0.0035), (-w + 0.013, w - 0.013, 0.129, 0.847, 0.012, y + 0.0070), (-w + 0.019, w - 0.019, 0.135, 0.841, 0.010, y + 0.0070), (-w + 0.020, w - 0.020, 0.136, 0.840, 0.010, y + 0.0035)], "rubber-black", caps=(False, False))
    return pivot(together("door", [front, s, *marks_, inner, *soap, seal]), HINGE)


def tub():
    k = "plastic-black-matte"; w = W; y0 = B0; out = [box("side", (min(s * w, s * (w - 0.003)), y0, 0.100), (max(s * w, s * (w - 0.003)), 0.295, 0.8655), k, bevel=0.0008) for s in (-1, 1)] + [box("back", (-w, 0.292, 0.100), (w, 0.295, 0.8655), k, bevel=0.0008), box("roof", (-w, y0, 0.8625), (w, 0.295, 0.8655), k, bevel=0.0008), box("under", (-w, y0, 0.100), (w, 0.295, 0.103), k, bevel=0.0008)]
    kick = box("kick", (-w + 0.004, F + 0.062, 0.0), (w - 0.004, F + 0.074, 0.1005), k, bevel=0.001); side = [box("wall", (s * (w - 0.004) if s < 0 else w - 0.012, F + 0.0735, 0), (-w + 0.012 if s < 0 else w - 0.004, 0.29, 0.1005), k, bevel=0) for s in (-1, 1)]
    for o in (*out, kick, *side): world_uv(o)
    together("body", [*out, kick, *side])
    # Inside: one steel shell with round corners, open to the front, a rim around it, rails, a spray arm, and the filter
    R = [(-IN, IN, FLOOR, TOP, 0.030, B0 - 0.0005), (-IN, IN, FLOOR, TOP, 0.030, B1 - 0.012), (-IN + 0.003, IN - 0.003, FLOOR + 0.003, TOP - 0.003, 0.028, B1 - 0.003), (-IN + 0.012, IN - 0.012, FLOOR + 0.012, TOP - 0.012, 0.022, B1)]
    shell = loft("liner", R, STEEL, caps=(False, True), **D); bm = bmesh.new(); bm.from_mesh(shell.data); bmesh.ops.reverse_faces(bm, faces=bm.faces[:]); bm.to_mesh(shell.data); bm.free(); harden(shell, 35)
    e = [(-W, W, 0.1005, 0.8655, 0.002, B0), (-W, W, 0.1005, 0.8655, 0.002, B0 - 0.002), (-IN - 0.004, IN + 0.004, FLOOR - 0.004, TOP + 0.004, 0.032, B0 - 0.004), (-IN, IN, FLOOR, TOP, 0.030, B0)]; p = [shell, loft("rim", e, STEEL, caps=(False, False), **D)]
    for s in (-1, 1): p.append(solid("rail", s * IN - (0.010 if s > 0 else 0), s * IN + (0 if s > 0 else 0.010), 0.545, 0.560, B0 + 0.010, B1 - 0.02, "plastic-silver-gray", r=0.003, e=0.001, **D))
    p += [turn("hub", [(0, 0.034), (0.016, 0.034), (0.020, 0.030), (0.022, 0.006), (0.034, 0.0), (0, 0.0)], "plastic-silver-gray", (0, 0, FLOOR), segments=24, **D), solid("arm", -0.200, 0.200, -0.020, 0.020, FLOOR + 0.030, FLOOR + 0.040, "plastic-silver-gray", r=0.018, e=0.003, plane="xy", **D), turn("filter", [(0, 0.004), (0.040, 0.004), (0.048, 0.002), (0.050, 0.0)], "steel-perforated-gray", (0.120, 0.100, FLOOR), segments=28, **D)]
    together("inside", p, "dynamic")


def basket(name, x, y0, y1, z, side, tines, wheels):
    """A rack of coated wire: floor, sides, and rows of tines. z: the top of the floor."""
    g = "plastic-gray-shell"; r = 0.0022; p = []; c = lambda h, d=0.0: rounded([(-x - d, y0 - d, h), (x + d, y0 - d, h), (x + d, y1 + d, h), (-x - d, y1 + d, h)], 0.030, 4, closed=True)
    p += [wire("rim", c(z + side, 0.004), 0.0032, g, closed=True, **D), wire("mid", c(z + side * 0.5, 0.002), r, g, closed=True, **D), wire("foot", c(z - r), r * 1.2, g, closed=True, **D)]
    n = 9
    for i in range(n + 1): u = -x + 2 * x * i / n; p.append(wire("bar", [(u, y0 - 0.004, z + side), (u, y0, z), (u, y1, z), (u, y1 + 0.004, z + side)], r, g, n=5, up=(1, 0, 0), **D))
    m = 7
    for i in range(1, m): v = y0 + (y1 - y0) * i / m; p.append(wire("rib", [(-x - 0.004, v, z + side), (-x, v, z - 2 * r), (x, v, z - 2 * r), (x + 0.004, v, z + side)], r, g, n=5, up=(0, 1, 0), **D))
    for tx, a, b, step, h in tines:
        for k in range(int(round((b - a) / step)) + 1): v = a + k * step; p.append(wire("tine", [(tx, v, z), (tx, v + 0.004, z + h * 0.8), (tx, v + 0.006, z + h)], r, g, n=5, up=(1, 0, 0), **D))
    if wheels: p += [turn("wheel", [(0.004, 0), (0.015, 0.001), (0.016, 0.004), (0.015, 0.009), (0.004, 0.010)], "plastic-silver-gray", (s * (x + 0.006) - (0.010 if s < 0 else 0), v, FLOOR + 0.017), "x", 18, **D) for s in (-1, 1) for v in (y0 + 0.08, y1 - 0.08)]
    return together(name, p, "dynamic")


def build():
    door(); tub()
    basket("rack-lower", 0.236, B0 + 0.018, B1 - 0.030, 0.185, 0.115, [(-0.185, -0.205, 0.165, 0.037, 0.075), (-0.085, -0.205, 0.165, 0.037, 0.075), (0.050, -0.205, -0.020, 0.037, 0.060)], True)
    basket("rack-upper", 0.236, B0 + 0.018, B1 - 0.030, 0.565, 0.080, [(-0.150, -0.200, 0.150, 0.070, 0.055), (0.150, -0.200, 0.150, 0.070, 0.055)], False)
