"""Leftovers in three clear boxes with blue lids: soup, pasta, and berries on top."""
from groceries import *


def build():
    P, G = [], []
    def tub(x, y, z, w, d, h, food):
        r = lambda e, c, q: (x - w / 2 + e, x + w / 2 - e, y - d / 2 + e, y + d / 2 - e, c, z + q); G.append(loft("tub", [r(0.0090, 0.012, 0.0004), r(0.0060, 0.016, 0.0010), r(0.0035, 0.018, 0.0060), r(0.0, 0.020, h - 0.010)], "glass-container", plane="xy", k=5, hard=False, angle=50, role="glass", caps=(True, False)))
        f = loft("food", [r(0.0110, 0.011, 0.0035), r(0.0062, 0.016, 0.0070), r(0.0030, 0.018, h * 0.70), r(0.0042, 0.018, h * 0.72), r(0.0200, 0.016, h * 0.725)], SK, plane="xy", k=5, hard=False, angle=50); i = SKIN.index(food); u = f.data.uv_layers.get("UVMap") or f.data.uv_layers.new(name="UVMap")
        for p in f.data.polygons:
            for l in p.loop_indices: c = f.data.vertices[f.data.loops[l].vertex_index].co; a, b = ((c.x - x) / w, (c.y - y) / d) if abs(p.normal.z) > 0.5 else (((c.x - x) / w, (c.z - z) / w - 0.3) if abs(p.normal.y) > abs(p.normal.x) else ((c.y - y) / w, (c.z - z) / w - 0.3)); u.data[l].uv = ((i % 4 + 0.5 + a * 0.94) / 4, (i // 4 + 0.5 + b * 0.94) / 4)
        P.append(f); L = "plastic-blue-satin"; P.append(loft("lid", [r(0.0012, 0.019, h - 0.0115), r(-0.0030, 0.022, h - 0.0110), r(-0.0036, 0.022, h - 0.0095), r(-0.0032, 0.022, h - 0.0025), r(-0.0010, 0.021, h - 0.0005), r(0.0040, 0.018, h), r(0.0065, 0.016, h - 0.0002), r(0.0085, 0.015, h - 0.0022), r(0.0140, 0.012, h - 0.0024)], L, plane="xy", k=5, hard=False, angle=45))
        for s in (-1, 1): P.append(solid("clip", x - w * 0.22, x + w * 0.22, z + h - 0.022, z + h - 0.003, y + s * (d / 2 + 0.0030), y + s * (d / 2 + 0.0062), L, r=0.003, e=0.0008))
    tub(-0.090, 0.0, 0.0, 0.165, 0.130, 0.070, "soup"); tub(0.090, 0.004, 0.0, 0.165, 0.130, 0.070, "pasta"); tub(-0.088, 0.002, 0.0701, 0.150, 0.118, 0.055, "berries"); together("food", P, "dynamic"); together("boxes", G, "glass")
