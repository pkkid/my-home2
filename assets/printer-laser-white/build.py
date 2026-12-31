"""A white desktop laser printer: paper drawer at the bottom, a slot and a sunken output tray on top, a small keypad."""
from bl.common import *
from famkit import *


def build():
    W, K, G = "plastic-white", "plastic-black-matte", "plastic-silver-gray"; X, Y, H = 0.200, 0.180, 0.220; parts = []; zt = 0.073
    # the body seen from the side: straight front, a gently rounded front top edge, tray falling toward the back
    side = [(-Y + 0.004, zt), (-Y + 0.002, 0.120), (-Y + 0.004, 0.168), (-Y + 0.009, 0.181), (-Y + 0.018, 0.188), (-Y + 0.030, 0.1905), (0.060, 0.2015), (0.080, 0.2045), (0.120, 0.214), (0.150, 0.219), (Y - 0.012, 0.220), (Y - 0.004, 0.217), (Y, 0.209), (Y, zt)]
    rows = [(-X + 0.006, 0.006), (-X + 0.0018, 0.0018), (-X, 0.0), (X, 0.0), (X - 0.0018, 0.0018), (X - 0.006, 0.006)]
    def ring(x, e): c = (0.0, 0.14); return [(x, c[0] + (y - c[0]) * (1 - e / Y), c[1] + (z - c[1]) * (1 - e / 0.075)) for y, z in side]
    body = loft("body", [ring(x, e) for x, e in rows], W, angle=35); world_uv(body); cut(body, (-0.128, -0.150, 0.138), (0.128, 0.072, 0.30)); harden(body, 35); world_uv(body); parts.append(body)
    fl = box("floor", (-0.1275, -0.149, 0.1545), (0.1275, 0.074, 0.1585), W, bevel=0.0005); fl.data.transform(Matrix.Rotation(math.radians(6), 4, "X")); parts.append(fl)
    parts.append(box("slot", (-0.112, 0.0530, 0.171), (0.112, 0.0575, 0.187), "rubber-black", bevel=0))
    for i in range(7): parts.append(box("rib", (-0.096 + i * 0.030, 0.040, 0.1635), (-0.0945 + i * 0.030, 0.0565, 0.178), W, bevel=0.0004))
    parts.append(box("drawer", (-X + 0.001, -Y, 0.013), (X - 0.001, Y - 0.002, zt - 0.0016), W, bevel=0.004)); parts.append(box("gap", (-X + 0.004, -Y + 0.006, zt - 0.003), (X - 0.004, Y - 0.006, zt + 0.002), "rubber-black", bevel=0))
    grip = [(x, z) for x, z in rounded([(-0.052, 0.0118), (0.052, 0.0118), (0.043, 0.031), (-0.043, 0.031)], 0.006, 3)]; g = slab("grip", grip, 0, 0.0009, G, edge=0.0003, steps=1); g.data.transform(Matrix.Translation((0, -Y + 0.0002, 0)) @ Matrix.Rotation(math.radians(90), 4, "X")); parts.append(g)
    parts.append(box("manual", (-0.128, -Y + 0.0012, 0.082), (0.128, -Y + 0.004, 0.137), W, bevel=0.0014)); parts.append(box("line", (-0.1295, -Y + 0.0025, 0.0805), (0.1295, -Y + 0.0036, 0.1385), "plastic-gray-shell", bevel=0)); parts.append(box("pull", (-0.020, -Y + 0.0002, 0.131), (0.020, -Y + 0.002, 0.1345), G, bevel=0.0006))
    p = [box("panel", (0.138, -0.150, 0.0), (0.188, -0.030, 0.0022), "plastic-gray-shell", bevel=0.0009), box("lcd", (0.146, -0.056, 0.0020), (0.180, -0.040, 0.0027), "screen-lcd-gray", bevel=0.0003)]
    for i in range(3):
        for j in range(2): p.append(box("key", (0.147 + j * 0.018, -0.083 - i * 0.014, 0.002), (0.161 + j * 0.018, -0.075 - i * 0.014, 0.0034), W, bevel=0.0005))
    p.append(place(lathe("go", [(0.0085, 0), (0.0085, 0.0012), (0.0076, 0.0018), (0, 0.0018)], G, segments=20), (0.163, -0.134, 0.002)))
    for q in p: q.data.transform(Matrix.Translation((0, 0, 0.1986)) @ Matrix.Rotation(math.atan2(0.011, 0.21), 4, "X")); parts.append(q)
    for s in (-1, 1):
        for i in range(9): parts.append(box("vent", (s * X - 0.0004, 0.040 + i * 0.012, 0.105), (s * X + 0.0004, 0.046 + i * 0.012, 0.135), "plastic-gray-shell", bevel=0))
        for y in (-0.14, 0.14): parts.append(box("foot", (s * 0.17 - 0.012, y - 0.012, 0), (s * 0.17 + 0.012, y + 0.012, 0.014), K, bevel=0.002))
    parts.append(box("socket", (0.10, Y - 0.001, 0.035), (0.128, Y + 0.0002, 0.055), K, bevel=0)); fuse("printer", parts)
