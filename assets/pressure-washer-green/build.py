"""A small electric pressure washer of our own design: a housing on two wheels, a hose reel under the handle, and the lance in its clips on the side. The lance is an object of its own, because visitors take it."""
from garagekit import *

GRN, DRK, BLK, SIL, RUB, ALU, YEL = "plastic-green-pine", "plastic-graphite", "plastic-black-satin", "plastic-silver-gray", "rubber-black", "metal-aluminum-satin", "plastic-sun-yellow"
D = dict(role="dynamic"); LX, LY = 0.212, -0.030      # where the lance hangs


def sect(w, y0, y1, z, r): return [V((x, y, z)) for x, y in rrect(-w, y0, w, y1, r, 6)]


def unit():
    p = [loft([sect(*q) for q in ((0.118, -0.108, 0.100, 0.050, 0.030), (0.134, -0.126, 0.112, 0.058, 0.040), (0.140, -0.134, 0.116, 0.100, 0.045), (0.140, -0.132, 0.116, 0.250, 0.045), (0.132, -0.118, 0.116, 0.400, 0.045), (0.120, -0.092, 0.114, 0.480, 0.045), (0.104, -0.070, 0.108, 0.505, 0.040))], GRN, 50, **D)]
    p.append(plate(rrect(-0.088, 0.118, 0.088, 0.330, [0.030, 0.030, 0.040, 0.040], 6), 0.016, DRK, 0.006, "xz", -0.1400, segments=3, **D))
    for k in range(7): p.append(box("slot", (-0.062, -0.1412, 0.146 + k * 0.016), (0.062, -0.1385, 0.153 + k * 0.016), "backing-black", bevel=0.0012, **D))
    p.append(loft([sect(*q) for q in ((0.1330, -0.1190, 0.1140, 0.3500, 0.044), (0.1372, -0.1245, 0.1178, 0.3530, 0.046), (0.1358, -0.1222, 0.1178, 0.3730, 0.046), (0.1310, -0.1160, 0.1140, 0.3760, 0.044))], SIL, 50, **D))      # a colored band all around
    p.append(turned([(0, 0), (0.026, 0), (0.026, 0.006), (0.020, 0.010), (0.018, 0.026), (0.015, 0.028), (0, 0.028)], (0.0, -0.108, 0.428), (0, -0.97, 0.25), BLK, 24, **D)); p.append(box("mark", (-0.002, -0.1390, 0.434), (0.002, -0.1330, 0.452), "plastic-white", bevel=0.0005, **D))
    for s in (-1, 1):
        p.append(turned(soften([(0, 0), (0.030, 0), (0.034, 0.006), (0.078, 0.008), (0.088, 0.002), (0.095, 0.006), (0.095, 0.036), (0.088, 0.040), (0.074, 0.034), (0, 0.034)], 0.003, 2, closed=False), (s * 0.142, 0.072, 0.095), (s, 0, 0), BLK, 40, **D)); p.append(turned([(0, 0), (0.022, 0), (0.022, 0.005), (0, 0.007)], (s * 0.176, 0.072, 0.095), (s, 0, 0), SIL, 24, **D))
        p.append(plate(soften([(-0.110, 0), (-0.070, 0), (-0.064, 0.060), (-0.116, 0.060)], 0.006, 3), 0.050, RUB, 0.004, "yz", s * 0.090 - 0.025, **D))
    p.append(pipe([(-0.132, 0.098, 0.430), (-0.132, 0.098, 0.880), (0.132, 0.098, 0.880), (0.132, 0.098, 0.430)], 0.0115, ALU, bend=0.034, segments=14, steps=7, **D)); p.append(pipe([(-0.094, 0.098, 0.880), (0.094, 0.098, 0.880)], 0.0155, RUB, bend=0, segments=16, **D))
    for s in (-1, 1): p.append(box("clamp", (s * 0.129 - 0.021, 0.076, 0.470), (s * 0.129 + 0.021, 0.120, 0.530), BLK, bevel=0.005, **D))
    # the reel, with the hose on it
    c = V((0, 0.030, 0.660)); p.append(rod((-0.132, 0.098, 0.660), (0.132, 0.098, 0.660), 0.008, BLK, 14, **D)); p.append(rod(c + V((0, -0.050, 0)), c + V((0, 0.072, 0)), 0.052, BLK, 28, **D))
    for y in (-0.056, 0.044): p.append(turned(soften([(0, 0), (0.118, 0), (0.124, 0.003), (0.124, 0.007), (0.118, 0.010), (0.060, 0.007), (0, 0.007)], 0.002, 2, closed=False), c + V((0, y, 0)), (0, 1, 0), DRK, 44, **D))
    for j, r in enumerate((0.060, 0.072, 0.084, 0.096)):
        for k in range(6 + j % 2): y = -0.038 + k * 0.0126 - (j % 2) * 0.0063 + 0.003; n = 26; p.append(pipe([c + V((r * math.cos(2 * math.pi * i / n), y, r * math.sin(2 * math.pi * i / n))) for i in range(n)], 0.0062, RUB, bend=0, segments=6, closed=True, **D))
    p.append(turned([(0, 0), (0.010, 0), (0.010, 0.034), (0.013, 0.036), (0.013, 0.062), (0, 0.064)], c + V((0.082, -0.054, 0.0)), (0, -1, 0), BLK, 18, **D))
    # clips for the lance, and the cord on its hook
    for z in (0.300, 0.560):
        x0 = 0.130 if z < 0.4 else 0.100; p.append(box("arm", (x0, LY - 0.010, z - 0.012), (LX - 0.014, LY + 0.010, z + 0.012), BLK, bevel=0.003, **D)); a = [(LX + 0.016 * math.cos(t), LY + 0.016 * math.sin(t)) for t in (math.radians(60 + 240 * i / 14) for i in range(15))]; b = [(LX + 0.0115 * math.cos(t), LY + 0.0115 * math.sin(t)) for t in (math.radians(300 - 240 * i / 14) for i in range(15))]; p.append(plate(a + b, 0.024, BLK, 0.0012, "xy", z - 0.012, **D))
    p.append(box("post", (0.100, LY - 0.010, 0.470), (0.118, LY + 0.010, 0.570), BLK, bevel=0.003, **D))
    fuse("washer", p, "dynamic")


def lance():
    X, Y = LX, LY; at = lambda y, z: V((X, Y + y, z)); p = []
    p.append(rod(at(0, 0.880), at(0, 0.100), 0.0082, ALU, 18, **D)); p.append(turned(soften([(0.0085, 0), (0.0150, 0.004), (0.0170, 0.020), (0.0170, 0.090), (0.0150, 0.106), (0.0085, 0.110)], 0.003, 3, closed=False), at(0, 0.735), (0, 0, -1), RUB, 24, **D))
    p.append(turned(soften([(0.0085, 0), (0.0135, 0.002), (0.0135, 0.036), (0.0110, 0.040), (0.0110, 0.062), (0.0145, 0.066), (0.0160, 0.084), (0.0090, 0.094), (0, 0.094)], 0.002, 2, closed=False), at(0, 0.130), (0, 0, -1), BLK, 24, **D)); p.append(turned([(0.0112, 0.045), (0.0126, 0.046), (0.0126, 0.057), (0.0112, 0.058)], at(0, 0.130), (0, 0, -1), YEL, 24, **D))
    gun = soften([(0.022, 0.866), (0.026, 0.960), (0.020, 0.998), (-0.010, 1.012), (-0.050, 1.030), (-0.108, 1.064), (-0.122, 1.040), (-0.078, 0.998), (-0.036, 0.968), (-0.022, 0.940), (-0.020, 0.866)], 0.010, 4); p.append(plate(gun, 0.034, DRK, 0.009, "yz", X - 0.017 - 0, segments=4, **D))
    p[-1].data.transform(Matrix.Translation((0, Y, 0))); p.append(plate([(Y + y, z) for y, z in soften([(-0.028, 0.944), (-0.046, 0.952), (-0.074, 0.980), (-0.082, 0.976), (-0.050, 0.940), (-0.030, 0.928)], 0.004, 3)], 0.012, SIL, 0.003, "yz", X - 0.006, **D))
    a, b = at(-0.030, 1.006), at(-0.108, 1.052); p.append(rod(a, b, 0.0172, RUB, 20, soft=0.004, **D)); d = (b - a).normalized(); p.append(turned([(0.0172, 0), (0.0110, 0.004), (0.0110, 0.026), (0.0080, 0.030), (0, 0.030)], b, d, BLK, 18, **D))
    o = fuse("lance", p, "dynamic"); hinge_at(o, at(-0.069, 1.029))


def build(): unit(); lance()
