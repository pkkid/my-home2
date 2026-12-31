"""A wide rectangular single bowl that hangs under the quartz, 5 mm wider than the cutout, with a basket strainer and a wire grid. z 0 is the lowest point of the bowl outside, the rim is at 0.225."""
from appliance import *
M = "metal-chrome-brushed"


def build():
    w, d, H = 0.376, 0.211, 0.225; R = lambda i, z, r: (-w + i, w - i, -d + i, d - i, r, z)
    bowl = loft("bowl", [R(-0.022, H - 0.002, 0.03), R(-0.022, H, 0.03), R(0, H, 0.024), R(0.0015, H - 0.004, 0.024), R(0.004, 0.045, 0.024), R(0.010, 0.022, 0.024), R(0.026, 0.0125, 0.03), R(0.060, 0.0100, 0.05), R(0.160, 0.0075, 0.045)], M, plane="xy", k=5, caps=(False, False), hard=False, angle=50)
    r = [Vector((x, y, 0.0075)) for x, y in rr(-w + 0.160, w - 0.160, -d + 0.160, d - 0.160, 0.045, 5)]; n = len(r); ring_ = []
    for p in r: a = math.atan2(p.y, p.x); ring_.append(Vector((0.055 * math.cos(a), 0.055 * math.sin(a), 0.0055)))
    floor = skin("floor", [r, ring_], M, caps=(False, False), hard=False, angle=50)
    for o in (bowl, floor):                                      # what faces the visitor from above
        big = max(o.data.polygons, key=lambda p: p.area * max(0, abs(p.normal.z)))
        if big.normal.z < 0: o.data.flip_normals()
    out = loft("coat", [(-w - 0.004, w + 0.004, -d - 0.004, d + 0.004, 0.026, H - 0.003), (-w - 0.004, w + 0.004, -d - 0.004, d + 0.004, 0.026, 0.02), (-w + 0.02, w - 0.02, -d + 0.02, d - 0.02, 0.03, 0.002)], "plastic-shade-gray", plane="xy", caps=(False, True))
    drain = lathe("drain", [(0.0556, 0.0045), (0.0556, 0.0066), (0.0545, 0.0074), (0.0490, 0.0073), (0.0410, 0.0062), (0.0372, 0.004), (0.0365, 0.0005), (0, 0.0)], CHROME, segments=48); cup = lathe("cup", [(0.0362, 0.0022), (0.0315, 0.0028), (0.0300, 0.0012), (0.0110, 0.0012), (0.0060, 0.0030), (0.0085, 0.0062), (0.0060, 0.0082), (0, 0.0086)], CHROME, segments=32)
    G = [wire("rim", rounded([(-0.335, -0.17, 0.032), (0.335, -0.17, 0.032), (0.335, 0.17, 0.032), (-0.335, 0.17, 0.032)], 0.03, 4, closed=True), 0.0030, CHROME, closed=True)]
    for i in range(15): x = -0.30 + i * 0.6 / 14; G += [wire("w", [(x, -0.17, 0.0345), (x, y, 0.0345)], 0.0018, CHROME, up=(0, 0, 1)) for y in ([0.17] if abs(x) > 0.065 else [-0.062])] + ([wire("w", [(x, 0.062, 0.0345), (x, 0.17, 0.0345)], 0.0018, CHROME)] if abs(x) <= 0.065 else [])
    G += [turn("foot", [(0.007, 0.010), (0.007, 0.028), (0, 0.030)], "rubber-black", (x, y, 0), segments=10) for x in (-0.31, 0.31) for y in (-0.145, 0.145)]
    together("bowl", [bowl, floor, out]); together("drain", [drain, cup], "dynamic"); together("grid", G, "dynamic")
