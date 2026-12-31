"""Exhaust fan with a light in the shower ceiling: a wide sloped white frame, a louvered gap, a raised middle panel with a square lens. Ceiling at z=0."""
from bl.common import *
from bathkit import *

P = "plastic-white"; W, D = 0.360, 0.390


def down(name, rings, mat, last=True, role="shell", angle=30):
    o = loft(name, [lay(rrect(w, d, r, 4), z) for w, d, r, z in rings], mat, last=last, role=role, angle=angle)
    if sum(p.normal.z * p.area for p in o.data.polygons) > 0: o.data.flip_normals()
    harden(o, angle); world_uv(o); return o


def build():
    frame = down("frame", [(W, D, 0.010, 0), (W, D, 0.010, -0.0045), (W - 0.002, D - 0.002, 0.010, -0.0062), (W - 0.006, D - 0.006, 0.009, -0.0072), (W - 0.112, D - 0.112, 0.006, -0.0330), (W - 0.116, D - 0.116, 0.006, -0.0338), (W - 0.120, D - 0.120, 0.006, -0.0334), (W - 0.121, D - 0.121, 0.006, -0.0310), (W - 0.121, D - 0.121, 0.006, -0.0120)], P, last=False); dark = down("dark", [(W - 0.120, D - 0.120, 0.006, -0.0118), (W - 0.121, D - 0.121, 0.006, -0.0119)], "rubber-black"); fins = []
    for s in (-1, 1):                                      # louvers around the middle panel
        for i in range(3): e = 0.0060 + i * 0.0062; a, b = (W - 0.121) / 2 - e, (D - 0.121) / 2 - e; fins += [box("fin", (s * a - 0.0009, -b, -0.0315), (s * a + 0.0009, b, -0.0180), P, bevel=0.0004), box("fin", (-a, s * b - 0.0009, -0.0315), (a, s * b + 0.0009, -0.0180), P, bevel=0.0004)]
    m = down("middle", [(0.186, 0.216, 0.005, -0.0130), (0.186, 0.216, 0.005, -0.0350), (0.184, 0.214, 0.005, -0.0368), (0.180, 0.210, 0.004, -0.0376), (0.128, 0.146, 0.004, -0.0392), (0.126, 0.144, 0.004, -0.0386), (0.125, 0.143, 0.004, -0.0360)], P, last=False); fuse("cover", [frame, dark, m] + fins); lens = down("bulb", [(0.1250, 0.1430, 0.004, -0.0365), (0.1246, 0.1426, 0.004, -0.0405), (0.1220, 0.1400, 0.004, -0.0424), (0.1140, 0.1320, 0.003, -0.0434)], "bulb-warm", role="light", angle=40)
