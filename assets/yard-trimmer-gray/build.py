"""A cordless string trimmer that hangs with its motor up on the first fork of the tool rail. z = 0 is the top of the prongs, the wall is y = 0."""
from garagekit import *

GRA, DARK, BLK, GRN, RUB, SIL = "plastic-gray-tool", "plastic-graphite", "plastic-black-satin", "plastic-green-tool", "rubber-black", "metal-silver-satin"
D = dict(role="dynamic")


def oval(w, d, z, y, e=0.8, n=28):
    """Cross-section across the shaft: half width, half depth."""
    return [V((w * math.copysign(abs(math.cos(t)) ** e, math.cos(t)), y + d * math.copysign(abs(math.sin(t)) ** e, math.sin(t)), z)) for t in (2 * math.pi * k / n for k in range(n))]


def build():
    Y = -0.062; p = []
    # motor housing: gray shell, black band with the battery on the room side, collar resting on the prongs
    p.append(loft([oval(*q) for q in ((0.030, 0.030, 0.000, Y), (0.040, 0.036, 0.004, Y), (0.046, 0.043, 0.022, Y - 0.002), (0.0500, 0.047, 0.060, Y - 0.002), (0.0515, 0.048, 0.110, Y - 0.002), (0.0505, 0.048, 0.160, Y - 0.002), (0.0465, 0.046, 0.195, Y - 0.002), (0.0390, 0.041, 0.213, Y - 0.002), (0.0260, 0.030, 0.221, Y - 0.002))], GRA, 50, **D))
    p.append(plate(rrect(-0.0310, 0.034, 0.0310, 0.186, [0.012, 0.012, 0.020, 0.020], 5), 0.030, BLK, 0.0060, "xz", Y - 0.0640, segments=3, **D)); p.append(plate(rrect(-0.0245, 0.044, 0.0245, 0.150, 0.008, 4), 0.006, DARK, 0.0022, "xz", Y - 0.0672, **D))
    p.append(box("latch", (-0.0125, Y - 0.0705, 0.156), (0.0125, Y - 0.060, 0.172), GRN, bevel=0.003, **D))
    for k in range(4): p.append(box("led", (-0.0135 + k * 0.0075, Y - 0.0676, 0.0520), (-0.0090 + k * 0.0075, Y - 0.0670, 0.0545), GRN, bevel=0, **D))
    for s in (-1, 1):
        for k in range(6): p.append(box("vent", (s * 0.0480 - 0.0035, Y - 0.018, 0.070 + k * 0.011), (s * 0.0480 + 0.0035, Y + 0.018, 0.0755 + k * 0.011), "backing-black", bevel=0.0012, **D))
        p.append(turned([(0.0040, 0), (0.0040, 0.001), (0, 0.001)], (s * 0.034, Y - 0.0385, 0.022), (0, -1, 0), SIL, 10, **D))
    # shaft: soft grip with a trigger, coupling, tube, loop handle
    p.append(loft([oval(a, b, z, Y, 0.95, 20) for a, b, z in ((0.0205, 0.0215, 0.001), (0.0195, 0.0210, -0.020), (0.0170, 0.0190, -0.045), (0.0165, 0.0185, -0.100), (0.0175, 0.0200, -0.150), (0.0205, 0.0225, -0.170), (0.0205, 0.0225, -0.182), (0.0160, 0.0170, -0.186))], RUB, 50, **D))
    p.append(plate(soften([(Y - 0.017, -0.050), (Y - 0.031, -0.060), (Y - 0.030, -0.082), (Y - 0.024, -0.108), (Y - 0.017, -0.116)], 0.006, 4), 0.012, BLK, 0.0028, "yz", -0.006, **D)); p.append(box("lock", (-0.0060, Y + 0.0150, -0.074), (0.0060, Y + 0.0220, -0.050), GRN, bevel=0.0025, **D))
    p.append(rod((0, Y, -0.180), (0, Y, -0.700), 0.0128, "metal-black-powder", 18, **D)); p.append(turned([(0.0128, 0), (0.0190, 0.004), (0.0205, 0.010), (0.0205, 0.040), (0.0225, 0.043), (0.0225, 0.058), (0.0200, 0.062), (0.0200, 0.086), (0.0170, 0.094), (0.0128, 0.096)], (0, Y, -0.222), (0, 0, -1), GRA, 26, **D))
    k = V((0.0265, Y, -0.270)); p += [rod(V((0.010, Y, -0.270)), k, 0.0045, SIL, 10, **D), turned([(0, 0), (0.0110, 0), (0.0130, 0.002), (0.0130, 0.009), (0.0110, 0.012), (0, 0.013)], k, (1, 0, 0), BLK, 10, 20, **D)]
    h = -0.480; p.append(pipe([(0, Y - 0.012, h), (0.050, Y - 0.018, h - 0.010), (0.066, Y - 0.105, h - 0.045), (-0.066, Y - 0.105, h - 0.045), (-0.050, Y - 0.018, h - 0.010)], 0.0105, BLK, bend=0.034, segments=12, steps=6, closed=True, **D)); p.append(pipe([(0.040, Y - 0.1048, h - 0.0448), (-0.040, Y - 0.1048, h - 0.0448)], 0.0125, RUB, bend=0, segments=14, **D)); p.append(turned([(0.0132, -0.020), (0.0190, -0.018), (0.0190, 0.018), (0.0132, 0.020)], (0, Y, h), (0, 0, 1), BLK, 20, **D))
    # lower tube leans out to the cutting head
    a, b = V((0, Y, -0.690)), V((0, Y, -1.300)); c = V((0, Y - 0.060, -1.430)); p.append(pipe([a, b, c], 0.0128, "metal-silver-satin", bend=0.09, segments=18, steps=7, **D)); p.append(turned([(0.0128, 0), (0.0165, 0.002), (0.0165, 0.046), (0.0128, 0.048)], (0, Y, -0.735), (0, 0, 1), BLK, 20, **D))
    d = (c - b).normalized(); ax = V((0, -0.62, -0.78)).normalized(); p.append(turned(soften([(0.0128, 0), (0.0205, 0.003), (0.0250, 0.022), (0.0385, 0.036), (0.0410, 0.046), (0.0410, 0.072), (0.0370, 0.080), (0, 0.080)], 0.008, 4, closed=False), c - d * 0.030, ax, GRA, 30, **D)); m = c - d * 0.030 + ax * 0.079
    p.append(turned([(0.022, 0), (0.022, 0.006), (0.050, 0.008), (0.054, 0.012), (0.054, 0.028), (0.050, 0.034), (0.030, 0.037), (0.028, 0.046), (0.022, 0.050), (0, 0.051)], m, ax, BLK, 36, **D)); p.append(turned([(0.0545, 0.016), (0.0552, 0.017), (0.0552, 0.022), (0.0545, 0.023)], m, ax, GRN, 36, **D))
    for q in range(8): t = 2 * math.pi * q / 8; u = ax.orthogonal().normalized(); w = ax.cross(u); e = m + (u * math.cos(t) + w * math.sin(t)) * 0.051 + ax * 0.020; p.append(moved(box("rib", (-0.004, -0.004, -0.010), (0.004, 0.004, 0.010), BLK, bevel=0.0015, **D), e, ax))
    # guard behind the head: a curved shield
    u = V((1, 0, 0)); w = ax.cross(u).normalized(); w = w if w.y > 0 else -w; secs = []
    for q in range(15): t = math.radians(-74 + 148 * q / 14); r = 0.136 + 0.008 * math.cos(2 * t); o = u * math.sin(t) + w * math.cos(t); z0 = m + ax * -0.004; secs.append([z0 + o * 0.034, z0 + o * (r - 0.006), z0 + o * r + ax * 0.004, z0 + o * r + ax * 0.042, z0 + o * (r - 0.003) + ax * 0.042, z0 + o * (r - 0.003) + ax * 0.008, z0 + o * (r - 0.010) + ax * 0.003, z0 + o * 0.034 + ax * 0.003])
    p.append(loft(secs, DARK, 40, **D)); fuse("trimmer", p, "dynamic")
