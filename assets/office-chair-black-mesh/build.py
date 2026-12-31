"""A black office chair: mesh back in a frame, padded seat, loop arms, five-star foot with casters."""
from famkit import *


def build():
    B_, P_, C = "plastic-black-satin", "plastic-black-matte", "fabric-speaker-black"; parts = []
    # five-star foot with twin casters
    for k in range(5):
        a = math.radians(90 + 72 * k); u = Vector((math.cos(a), math.sin(a), 0)); s = Vector((-u.y, u.x, 0)); R = 0.248
        parts.append(bar("arm", [u * 0.020 + Vector((0, 0, 0.098)), u * 0.08 + Vector((0, 0, 0.096)), u * 0.17 + Vector((0, 0, 0.083)), u * (R + 0.016) + Vector((0, 0, 0.069))], [0.046, 0.044, 0.036, 0.028], [0.030, 0.028, 0.022, 0.014], B_, across=s, r=0.006, corner=3, ease=0.003))
        d = Vector((math.cos(a + 0.9 + k * 1.3), math.sin(a + 0.9 + k * 1.3), 0)); ax = Vector((-d.y, d.x, 0)); c = u * R - d * 0.012 + Vector((0, 0, 0.0245)); parts.append(rod("pin", [u * R + Vector((0, 0, 0.040)), u * R + Vector((0, 0, 0.066))], 0.0055, "metal-chrome-brushed", segments=10))
        for q in (-1, 1): w = turned("wheel", [(0, -0.0075), (0.0200, -0.0075), (0.0235, -0.0060), (0.0245, -0.0030), (0.0245, 0.0045), (0.0225, 0.0075), (0.0120, 0.0085), (0, 0.0088)], P_, segments=22, angle=30); parts.append(place(w, c + ax * q * 0.0135, ax * q))
        hood = [[c + d * math.cos(t) * r + Vector((0, 0, math.sin(t) * r)) + ax * h for h in (-0.0055, 0.0055)] for t, r in [(math.radians(v), 0.0275) for v in (-10, 20, 50, 80, 110, 140, 170)]]; parts.append(bar("hood", [c + d * math.cos(math.radians(v)) * 0.0215 + Vector((0, 0, math.sin(math.radians(v)) * 0.0215)) for v in (-15, 15, 45, 75, 105, 135, 165)], 0.0115, 0.010, B_, across=ax, r=0.002, corner=1, ease=0))
    parts += [turned("hub", [(0, 0.072), (0.030, 0.072), (0.034, 0.078), (0.034, 0.110), (0.030, 0.116), (0, 0.117)], B_, segments=28), turned("sleeve", [(0.0245, 0.112), (0.0245, 0.250), (0.0225, 0.253), (0.0150, 0.254), (0.0140, 0.254), (0.0140, 0.370)], P_, segments=24)]
    parts += [box("tilt", (-0.075, -0.085, 0.362), (0.075, 0.095, 0.402), P_, bevel=0.008), rod("lever", [(0.07, -0.02, 0.378), (0.16, -0.02, 0.374), (0.215, -0.02, 0.366)], [0.0045, 0.0045, 0.0045], "metal-black-powder", segments=8), box("paddle", (0.205, -0.032, 0.360), (0.245, -0.008, 0.369), B_, bevel=0.003)]
    # seat
    out = []
    for i in range(44): q = 2 * math.pi * i / 44; x = 0.245 * math.copysign(abs(math.cos(q)) ** 0.42, math.cos(q)); y = 0.232 * math.copysign(abs(math.sin(q)) ** 0.42, math.sin(q)); out.append((x * (1.0 - 0.05 * (y > 0) * y / 0.232), y - 0.034))
    pan = slab("pan", [(x * 0.95, (y + 0.034) * 0.95 - 0.034) for x, y in out], 0.402, 0.424, P_, edge=0.006, steps=2); seat = cushion("seat", out, 0.420, 0.480, C, edge=0.026, crown=0.010, bulge=0.004, rings=7, seed=3, wrinkle=0.0014)
    for v in seat.data.vertices: t = max(0.0, (-v.co.y - 0.160) / 0.11); v.co.z -= 0.022 * t * t
    parts += [pan, seat]
    # back: a bent frame with mesh pulled over it
    lean = lambda z: 0.196 + 0.034 * math.sin((z - 0.52) / 0.44 * math.pi * 0.9 + 0.3) * 0 + 0.070 * ((z - 0.52) / 0.44) ** 1.35 - 0.020 * math.sin(math.pi * min(1, max(0, (z - 0.52) / 0.30))); hug = lambda x: -0.042 * (x / 0.23) ** 2
    ring = []
    for i in range(72): q = 2 * math.pi * i / 72; z = 0.735 + 0.212 * math.copysign(abs(math.sin(q)) ** 0.50, math.sin(q)); x = (0.222 - 0.018 * (0.735 - z) / 0.21 * -1 * (z > 0.735) - 0.016 * (z < 0.735) * (0.735 - z) / 0.21) * math.copysign(abs(math.cos(q)) ** 0.50, math.cos(q)); ring.append(Vector((x, lean(z) + hug(x), z)))
    rr = []
    for i, p in enumerate(ring):
        d = (ring[(i + 1) % 72] - ring[i - 1]).normalized(); y = Vector((0, 1, 0)); y = (y - d * y.dot(d)).normalized(); s = d.cross(y); rr.append([p + s * a + y * b for a, b in rect(0.020, 0.024, 0.007, 2)])
    parts.append(loft("frame", rr, B_, closed=True, hard=False, angle=50)); n = 14; G = []
    for j in range(n + 1):
        z = 0.735 + 0.208 * (2 * j / n - 1); w = (0.222 - (0.018 if z > 0.735 else 0.016) * abs(z - 0.735) / 0.21) * min(1.0, max(0.0, 1 - (abs(z - 0.735) / 0.212) ** 4) ** 0.25); G.append([(w * (2 * i / n - 1), lean(z) + hug(w * (2 * i / n - 1)) - 0.0075 + 0.010 * (1 - (2 * i / n - 1) ** 2) * (1 - (2 * j / n - 1) ** 2), z) for i in range(n + 1)])
    parts.append(shell("mesh", G, "fabric-mesh-black", thick=0.0022, edges=False, angle=60)); z = 0.655; parts.append(bar("lumbar", [(x, lean(z) + hug(x) + 0.013, z) for x in np.linspace(-0.210, 0.210, 13)], 0.045, 0.010, B_, across=(0, 0, 1), r=0.004, ease=0))
    parts.append(bar("spine", smooth_line([(0, 0.060, 0.385), (0, 0.165, 0.386), (0, 0.236, 0.420), (0, 0.238, 0.520), (0, lean(0.66) + 0.028, 0.660), (0, lean(0.70) + 0.026, 0.700)], 16), [0.085, 0.085, 0.082, 0.080, 0.078, 0.075, 0.074, 0.073, 0.072, 0.071, 0.070, 0.070, 0.070, 0.068, 0.066, 0.062, 0.060], 0.020, B_, across=(1, 0, 0), r=0.006, corner=3))
    for s in (-1, 1):                                          # arms: one loop from under the seat, up, along, and down to the back
        L = smooth_line([(s * 0.150, 0.020, 0.408), (s * 0.236, 0.015, 0.409), (s * 0.268, 0.005, 0.440), (s * 0.271, -0.030, 0.540), (s * 0.270, -0.085, 0.630), (s * 0.268, -0.090, 0.668), (s * 0.266, -0.040, 0.690), (s * 0.264, 0.060, 0.690), (s * 0.256, 0.150, 0.672), (s * 0.232, 0.196, 0.640), (s * 0.200, lean(0.62) + 0.012, 0.620)], 40)
        parts.append(bar("arm", L, 0.030, 0.019, B_, across=(0.25 * s, 0.0, 0.0) if False else [(1, 0, 0.0) if i > 6 else (0, 1, 0) for i in range(41)], r=0.007, corner=3)); parts.append(bar("pad", [(s * (0.267 - 0.00002 * i), -0.070 + 0.0225 * i, 0.7025 - 0.0008 * (i - 4) ** 2 * 0.25) for i in range(9)], [0.036, 0.044, 0.046, 0.046, 0.046, 0.046, 0.045, 0.042, 0.034], 0.016, P_, across=(1, 0, 0), r=0.007, corner=3))
    fuse("chair", parts)
