"""Garage ceiling light: a white steel channel with a wrapped white lens and two tubes inside. Ceiling at z=0, long side along x."""
from bl.common import *
from hallkit import *



def build():
    L, W = 0.610, 0.060; WHITE = "paint-trim-white"; pan = [box("top", (-L + 0.012, -0.044, -0.0140), (L - 0.012, 0.044, 0.0), WHITE, 0.0012)]
    half = [(-0.0570, -0.0060), (-0.0590, -0.0090), (-0.0598, -0.0180), (-0.0592, -0.0330), (-0.0565, -0.0480), (-0.0500, -0.0600), (-0.0400, -0.0665), (-0.0200, -0.0692), (0.0, -0.0698)]; prof = half + [(-y, z) for y, z in half[-2::-1]]; X = [-L + 0.004 + (2 * L - 0.008) * k / 8 for k in range(9)]
    lens = sheet("lens", [[(x, y, z) for x in X] for y, z in prof], "lens-acrylic-white", thick=0.0014, angle=40); lens.data.flip_normals() if lens.data.polygons[0].center.y * lens.data.polygons[0].normal.y < 0 else None
    for s in (-1, 1):
        o = extrude("end", [(y * 1.004, z - (0.0003 if z < -0.03 else -0.0060 if z > -0.007 else 0)) for y, z in prof], 0.0085, WHITE, "x", s * L if s < 0 else L - 0.0085, 0.0014); pan.append(o)
        for y in (-0.024, 0.024): pan.append(box("socket", (min(s * (L - 0.009), s * (L - 0.024)), y - 0.0095, -0.0470), (max(s * (L - 0.009), s * (L - 0.024)), y + 0.0095, -0.0138), "plastic-white", 0.0015))
    fuse("channel", pan)
    for i, y in enumerate((-0.024, 0.024)):
        q = L - 0.0240; t = lathe(f"tube-{i + 1}", [(0.0, -q), (0.0110, -q), (0.0128, -q + 0.004), (0.0128, q - 0.004), (0.0110, q), (0.0, q)], "bulb-warm", segments=16, role="light"); smooth(t, 40); place(t, (0, y, -0.0360), (1, 0, 0))
