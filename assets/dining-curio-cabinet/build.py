"""Honey cherry display cabinet: two glass doors in front, a leaded window in each side, glass shelves, a drawer front below, and a wide molded top."""
from shapes import *

M = "wood-cherry-honey"; W, D, H = 0.500, 0.220, 1.580; Z0, Z1 = 0.250, 1.430


def build():
    p = [board("top", (-W - 0.012, -D - 0.012, H - 0.026), (W + 0.012, D, H), M, "x", 0.007, 1), board("neck", (-W + 0.004, -D + 0.004, H - 0.046), (W - 0.004, D, H - 0.026), M, "x", 0.005, 2), board("floor", (-W + 0.02, -D + 0.02, Z0 - 0.030), (W - 0.02, D - 0.01, Z0 - 0.008), M, "x", 0.001, 3), board("lid", (-W + 0.02, -D + 0.02, Z1 + 0.055), (W - 0.02, D - 0.01, Z1 + 0.070), M, "x", 0.001, 4)]
    p.append(board("back", (-W + 0.01, D - 0.012, 0.03), (W - 0.01, D, H - 0.04), M, "z", 0.001, 5)); g = []; lead = []
    for s in (-1, 1):                                             # sides: two stiles, a high base, a narrow head
        x0, x1 = s * (W - 0.012), s * (W - 0.036)
        for a, b, k in ((-D + 0.012, -D + 0.092, 0), (D - 0.092, D - 0.001, 1)): p.append(board("stile", (x0, a, 0), (x1, b, H - 0.044), M, "z", 0.0025, 10 + k + 3 * s))
        p.append(board("base", (x0, -D + 0.092, 0.035), (x1, D - 0.092, Z0), M, "y", 0.002, 20 + s)); p.append(board("head", (x0, -D + 0.092, Z1), (x1, D - 0.092, H - 0.044), M, "y", 0.002, 24 + s)); ya, yb = -D + 0.092, D - 0.092; xg = s * (W - 0.024)
        q = [(xg, ya, Z0), (xg, yb, Z0), (xg, yb, Z1), (xg, ya, Z1)]; g.append(pane("side", q if s > 0 else q[::-1]))
        for i in range(1, 4): y = ya + (yb - ya) * i / 4; lead.append(box("lead", (xg - 0.0028, y - 0.0026, Z0), (xg + 0.0028, y + 0.0026, Z1), "metal-lead-dark", 0.001))
        for i in range(1, 14): z = Z0 + (Z1 - Z0) * i / 14; lead.append(box("lead", (xg - 0.0028, ya, z - 0.0026), (xg + 0.0028, yb, z + 0.0026), "metal-lead-dark", 0.001))
        for y0, y1, za, zb in ((ya, ya + 0.007, Z0, Z1), (yb - 0.007, yb, Z0, Z1), (ya, yb, Z0, Z0 + 0.007), (ya, yb, Z1 - 0.007, Z1)): p.append(box("bead", (x0 - s * 0.003, y0, za), (x0 - s * 0.017, y1, zb), M, 0.002))
    y0, y1 = -D, -D + 0.022; xs = W - 0.012                       # front: a drawer front, two doors
    p += [board("rail", (-xs + 0.002, y0 + 0.012, 0.035), (xs - 0.002, y0 + 0.034, 0.062), M, "x", 0.002, 30), board("drawer", (-xs + 0.004, y0, 0.066), (xs - 0.004, y1, 0.216), M, "x", 0.004, 31), board("rail", (-xs + 0.002, y0 + 0.012, 0.218), (xs - 0.002, y0 + 0.034, Z0 - 0.004), M, "x", 0.002, 32), board("rail", (-xs + 0.002, y0 + 0.012, Z1 + 0.052), (xs - 0.002, y0 + 0.034, H - 0.044), M, "x", 0.002, 33)]; za, zb, f = Z0 - 0.002, Z1 + 0.050, 0.052
    for s in (-1, 1):
        a, b = s * 0.0015, s * (xs - 0.003); p += [board("stile", (a, y0, za), (a + s * f, y1, zb), M, "z", 0.003, 40 + s), board("stile", (b - s * f, y0, za), (b, y1, zb), M, "z", 0.003, 44 + s), board("rail", (a + s * f, y0, za), (b - s * f, y1, za + f), M, "x", 0.003, 48 + s), board("rail", (a + s * f, y0, zb - f), (b - s * f, y1, zb), M, "x", 0.003, 52 + s)]
        q = sorted((a + s * f, b - s * f)); g.append(pane("door", [(q[0], y0 + 0.011, za + f), (q[1], y0 + 0.011, za + f), (q[1], y0 + 0.011, zb - f), (q[0], y0 + 0.011, zb - f)])); knob = lambda x, z: place(turned("knob", [(0, 0), (0.005, 0), (0.0045, 0.010), (0.010, 0.015), (0.0125, 0.021), (0.009, 0.026), (0, 0.0275)], M, 24), (x, y0, z), (0, -1, 0)); p.append(knob(s * 0.027, 0.86)); p.append(knob(s * 0.24, 0.141))
        p += [box("hinge", (b - s * 0.001, y0 - 0.003, z - 0.030), (b + s * 0.005, y0 + 0.010, z + 0.030), "metal-bronze-dark", 0.0015) for z in (za + 0.13, zb - 0.13)]
    for z in (0.56, 0.86, 1.15): g.append(box("shelf", (-W + 0.040, -D + 0.034, z - 0.007), (W - 0.040, D - 0.016, z), "glass-clear", bevel=0.0012, role="glass")); world_uv(g[-1])
    fuse("cabinet", p); fuse("leads", lead); o = fuse("panes", g); o["role"] = "glass"
