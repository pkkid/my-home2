"""White wall cabinets over the washer and dryer: four raised-panel doors in two pairs, nickel pulls where they meet, visible nickel hinges, a small crown at the ceiling. Back at y=0.185."""
from bl.common import *
from bathkit import *

P = "paint-cabinet-white"; N = "metal-nickel-polished"; W, D, HH = 1.398, 0.370, 0.880; X = W / 2; BF, B = -0.150, D / 2; Z0, Z1 = 0.022, HH - 0.062; DW = 0.329


def door(cx, z0, z1):
    k = 0.056; R = [(0, 0, 0.002), (0, 0.0120, 0.002), (0.0010, 0.0150, 0.002), (0.0040, 0.0172, 0.002), (0.0080, 0.0180, 0.002), (k, 0.0180, 0.0010), (k + 0.0015, 0.0165, 0.0010), (k + 0.0035, 0.0125, 0.0010), (k + 0.0065, 0.0095, 0.0010), (k + 0.0100, 0.0090, 0.0010), (k + 0.0108, 0.0098, 0.0010), (k + 0.0330, 0.0155, 0.0010), (k + 0.0338, 0.0168, 0.0010), (k + 0.0350, 0.0172, 0.0010)]; return panel("door", DW, z1 - z0, R, P, at=(cx, BF, (z0 + z1) / 2), corner=2, angle=28)


def pull(x, z):
    y = BF - 0.018; L = 0.050; o = [turned("bar", [(0, -L - 0.0105), (0.0030, -L - 0.0098), (0.0046, -L - 0.0072), (0.0036, -L - 0.0042), (0.0026, -L - 0.0032), (0.0044, -L - 0.0018), (0.0044, -L + 0.0030), (0.0030, -L + 0.0044), (0.0032, -0.010), (0.0038, 0), (0.0032, 0.010), (0.0030, L - 0.0044), (0.0044, L - 0.0030), (0.0044, L + 0.0018), (0.0026, L + 0.0032), (0.0036, L + 0.0042), (0.0046, L + 0.0072), (0.0030, L + 0.0098), (0, L + 0.0105)], N, segments=16, at=(x, y - 0.0250, z))]
    for s in (-1, 1): o.append(turned("stem", [(0.0072, 0), (0.0072, 0.0012), (0.0048, 0.0030), (0.0034, 0.0060), (0.0034, 0.0250)], N, segments=14, at=(x, y, z + s * L), toward=(0, -1, 0)))
    return o


def hinge(x, z, s):
    """Leaf on the frame, knuckle beside the door. s: side of the door it is on."""
    y = BF; l = 0.026; o = [turned("knuckle", [(0, -l - 0.0045), (0.0026, -l - 0.0035), (0.0020, -l), (0.0040, -l), (0.0040, -0.0092), (0.0036, -0.0088), (0.0040, -0.0084), (0.0040, 0.0084), (0.0036, 0.0088), (0.0040, 0.0092), (0.0040, l), (0.0020, l), (0.0026, l + 0.0035), (0, l + 0.0045)], N, segments=12, at=(x + s * 0.0030, y - 0.0040, z))]
    a, b = sorted((x + s * 0.004, x + s * 0.0165)); o.append(box("leaf", (a, y - 0.0016, z - l), (b, y + 0.0002, z + l), N, bevel=0.0006)); a, b = sorted((x + s * 0.002, x - s * 0.0120)); o += [turned("screw", [(0.0030, 0), (0.0026, 0.0009), (0, 0.0014)], N, segments=10, at=(x + s * 0.0115, y - 0.0016, z + q), toward=(0, -1, 0)) for q in (-0.016, 0.016)]; return o


def build():
    b = lambda lo, hi, e=0.0012: box("part", lo, hi, P, bevel=e); body = [b((-X, BF, 0), (X, B, HH - 0.0005))]; c = [-1.5 * 0.3455, -0.5 * 0.3455, 0.5 * 0.3455, 1.5 * 0.3455]; c = [v + d for v, d in zip(c, (0.0065, -0.0065, 0.0065, -0.0065))]; metal = []
    for i, x in enumerate(c):
        body.append(door(x, Z0, Z1)); s = 1 if i % 2 == 0 else -1; metal += pull(x + s * (DW / 2 - 0.028), Z0 + 0.105)
        for z in (Z0 + 0.075, Z1 - 0.075): metal += hinge(x - s * DW / 2, z, -s)
    prof = [(0.0, HH - 0.0500), (0.0050, HH - 0.0500), (0.0065, HH - 0.0480), (0.0065, HH - 0.0420), (0.0080, HH - 0.0400), (0.0100, HH - 0.0340), (0.0140, HH - 0.0250), (0.0205, HH - 0.0165), (0.0270, HH - 0.0115), (0.0300, HH - 0.0100), (0.0300, HH - 0.0070), (0.0340, HH - 0.0055), (0.0350, HH)]; o = loft("crown", [[(x, BF - i, z) for x in (-X, X)] for i, z in prof], P, wrap=False, angle=30)
    if sum(p.normal.y * p.area for p in o.data.polygons) > 0: o.data.flip_normals()
    harden(o, 30); world_uv(o); caps = [loft("cap", [[(s * X, BF - i, z) for i, z in prof], [(s * X, BF + 0.001, z) for i, z in prof]], P, wrap=False) for s in (-1, 1)]
    for s, q in zip((-1, 1), caps):
        if sum(p.normal.x for p in q.data.polygons) * s < 0: q.data.flip_normals()
    fuse("cabinets", body + [o] + caps); fuse("hardware", metal, "dynamic")
