"""A tall, narrow computer tower: flat gray side panels, a mesh front, and a band of oiled wood with finger joints around the top."""
from bl.common import *
from famkit import *


def build():
    X, Y, H = 0.100, 0.200, 0.410; G, W, K = "paint-furniture-graphite", "wood-birch-amber", "plastic-black-matte"; b0, b1 = H - 0.043, H - 0.007; parts = []
    parts.append(box("core", (-X + 0.0035, -Y + 0.006, 0.016), (X - 0.0035, Y - 0.004, H - 0.004), K, bevel=0.002))
    for s in (-1, 1): x0, x1 = sorted((s * X, s * (X - 0.004))); parts.append(box("side", (x0, -Y + 0.001, 0.014), (x1, Y - 0.001, b0 - 0.0008), G, bevel=0.0012))
    parts.append(box("front", (-X + 0.0052, -Y, 0.040), (X - 0.0052, -Y + 0.005, b0 - 0.0008), G, bevel=0.0012)); parts.append(box("chin", (-X + 0.0052, -Y, 0.0155), (X - 0.0052, -Y + 0.006, 0.0385), "plastic-silver-gray", bevel=0.0012))
    for x in (-0.030, 0.010): parts.append(box("port", (x, -Y - 0.0002, 0.0245), (x + 0.013, -Y + 0.002, 0.0295), "rubber-black", bevel=0.0004))
    parts.append(box("port", (0.044, -Y - 0.0002, 0.0250), (0.053, -Y + 0.002, 0.0285), "rubber-black", bevel=0.0004))
    parts.append(place(lathe("power", [(0.0055, 0), (0.0055, 0.0006), (0.0048, 0.0012), (0, 0.0012)], "metal-aluminum-satin", segments=20), (-0.062, -Y, 0.027), (0, -1, 0)))
    t = 0.0095; n = 5; h = (b1 - b0) / n                    # wood band, four boards with fingers that pass each other at the corners
    for s in (-1, 1):
        for k in range(n):
            long = k % 2 == 0; y = Y if long else Y - t; x = X if not long else X - t; z0, z1 = b0 + k * h, b0 + (k + 1) * h
            for q in (-1, 1): lo, hi = sorted((s * X, s * (X - t))); a, b = sorted((q * y, q * (Y - 0.016))); parts.append(board("finger", (lo, a, z0), (hi, b, z1), W, "y", seed=3 + s, bevel=0)); lo, hi = sorted((s * Y, s * (Y - t))); a, b = sorted((q * x, q * (X - 0.016))); parts.append(board("finger", (a, lo, z0), (b, hi, z1), W, "x", seed=8 + s, bevel=0))
        lo, hi = sorted((s * X, s * (X - t))); parts.append(board("band", (lo, -Y + 0.0158, b0), (hi, Y - 0.0158, b1), W, "y", seed=3 + s, bevel=0.0006)); lo, hi = sorted((s * Y, s * (Y - t))); parts.append(board("band", (-X + 0.0158, lo, b0), (X - 0.0158, hi, b1), W, "x", seed=8 + s, bevel=0.0006))
    for sx in (-1, 1):                                      # end grain of the fingers, darker than the boards
        for sy in (-1, 1):
            for k in range(n):
                z0, z1 = b0 + k * h + 0.0004, b0 + (k + 1) * h - 0.0004
                if k % 2 == 0: parts.append(board("end", (sx * (X - 0.0006), sy * (Y - 0.001), z0), (sx * (X - t + 0.0004), sy * (Y + 0.00015), z1), "wood-russet-varnished", "z", seed=k, bevel=0))
                else: parts.append(board("end", (sx * (X - 0.001), sy * (Y - 0.0006), z0), (sx * (X + 0.00015), sy * (Y - t + 0.0004), z1), "wood-russet-varnished", "z", seed=k, bevel=0))
    parts.append(box("lid", (-X, -Y, b1 + 0.0006), (X, Y, H), G, bevel=0.0016))
    for i in range(14):                                     # air slots in the lid
        for q in (-1, 1): parts.append(box("slot", (q * 0.040 - 0.032, -0.135 + i * 0.0205, H - 0.0004), (q * 0.040 + 0.032, -0.1295 + i * 0.0205, H + 0.00012), "rubber-black", bevel=0))
    parts.append(box("back", (-X + 0.012, Y - 0.005, 0.03), (X - 0.012, Y - 0.0015, b0 - 0.012), "metal-aluminum-satin", bevel=0.0006))
    ring = [(0.043 * math.cos(a), 0.043 * math.sin(a)) for a in (2 * math.pi * k / 24 for k in range(24))]; fz = 0.29
    parts.append(place(lathe("fan-dark", [(0.044, 0), (0.044, 0.0006), (0, 0.0006)], "rubber-black", segments=24), (0.022, Y - 0.0016, fz), (0, 1, 0)))
    for r in (0.043, 0.032, 0.021, 0.010): parts.append(rod("grill", [(0.022 + r * math.cos(a), Y - 0.0003, fz + r * math.sin(a)) for a in (2 * math.pi * k / 24 for k in range(24))], 0.0008, "metal-aluminum-satin", segments=4, closed=True))
    for a in (45, 135): c, s = 0.043 * math.cos(math.radians(a)), 0.043 * math.sin(math.radians(a)); parts.append(rod("grill", [(0.022 - c, Y - 0.0006, fz - s), (0.022 + c, Y - 0.0006, fz + s)], 0.0008, "metal-aluminum-satin", segments=4))
    for i in range(6): parts.append(box("plate", (-0.078, Y - 0.002, 0.075 + i * 0.019), (0.030, Y - 0.0006, 0.090 + i * 0.019), "steel-brushed", bevel=0.0004))
    parts.append(box("ports", (-0.080, Y - 0.002, 0.225), (-0.044, Y - 0.0004, 0.345), "metal-black-powder", bevel=0.0004))
    for x in (-1, 1):
        for y in (-1, 1): parts.append(box("foot", (x * 0.070 - 0.016, y * 0.160 - 0.022, 0), (x * 0.070 + 0.016, y * 0.160 + 0.022, 0.017), "rubber-black", bevel=0.002))
    fuse("tower", parts)
