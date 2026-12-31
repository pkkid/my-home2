"""Small flat wall lantern: a flat black box with closed sides, a pale frosted front split by thin bars, and a bulb inside. The back is at y=0, the origin in the middle of it."""
from bl.common import *
from porchkit import *

BLACK = "metal-black-powder"


def build():
    w, h, d = 0.060, 0.125, 0.088; p = [prism("plate", [(0, 0.040, 0.088, 0.005), (0.0060, 0.040, 0.088, 0.005), (0.0080, 0.038, 0.086, 0.004)], BLACK, wall=True)]; y0, y1 = -d + 0.0020, -0.0120; z0, z1 = -h + 0.0042, h - 0.0140; b = 0.0085; x = w - 0.004
    for s in (-1, 1):
        for y in (y0, y1 - b): p.append(box("post", (min(s * x, s * (x - b)), y, z0), (max(s * x, s * (x - b)), y + b, z1), BLACK, 0.0012))
    for z in (z0 - 0.0040, z1 - 0.0040): p.append(box("rail", (-x - 0.001, y0 - 0.001, z), (x + 0.001, y0 + b + 0.001, z + 0.0095), BLACK, 0.0012)); p.append(box("rail", (-x - 0.001, y1 - b - 0.001, z), (x + 0.001, y1 + 0.001, z + 0.0095), BLACK, 0.0012)); p += [box("rail", (min(s * (x + 0.001), s * (x - b)), y0 + b, z), (max(s * (x + 0.001), s * (x - b)), y1 - b, z + 0.0095), BLACK, 0.0012) for s in (-1, 1)]
    p.append(box("arm", (-0.020, y1 - 0.002, z1 - 0.040), (0.020, -0.006, z1 - 0.012), BLACK, 0.0015)); p.append(box("back", (-x + 0.003, y1 - 0.0045, z0 + 0.002), (x - 0.003, y1 - 0.0030, z1 - 0.001), BLACK, 0)); p.append(box("floor", (-0.018, y0 + 0.012, z0 - 0.0035), (0.018, y1 - 0.004, z0 + 0.0010), BLACK, 0.0005))
    ym = (y0 + y1) / 2; hy = (y1 - y0) / 2; p.append(prism("top", [(z1 + 0.0050, w - 0.0015, hy + 0.0005, 0.002), (h - 0.0010, w - 0.0015, hy + 0.0005, 0.002), (h, w - 0.0030, hy - 0.001, 0.002)], BLACK, center=(0, ym)))
    # panes with a slim cross bar at two heights and one upright bar
    g = [box("front", (-x + b - 0.001, y0 + 0.0028, z0 + 0.004), (x - b + 0.001, y0 + 0.0050, z1 - 0.003), "glass-frosted-white", 0)]
    g += [box("side", (min(s * (x - 0.0028), s * (x - 0.0050)), y0 + b - 0.001, z0 + 0.004), (max(s * (x - 0.0028), s * (x - 0.0050)), y1 - b + 0.001, z1 - 0.003), BLACK, 0) for s in (-1, 1)]; p += g[1:]; g = g[:1]
    for z in (z0 + (z1 - z0) * 0.36, z0 + (z1 - z0) * 0.70): p.append(box("bar", (-x + b - 0.0005, y0 + 0.0008, z - 0.0018), (x - b + 0.0005, y0 + 0.0030, z + 0.0018), BLACK, 0.0005)); p += [box("bar", (min(s * (x - 0.0008), s * (x - 0.0030)), y0 + b - 0.0005, z - 0.0018), (max(s * (x - 0.0008), s * (x - 0.0030)), y1 - b + 0.0005, z + 0.0018), BLACK, 0.0005) for s in (-1, 1)]
    p.append(box("bar", (-0.0018, y0 + 0.0009, z0 + 0.004), (0.0018, y0 + 0.0029, z1 - 0.003), BLACK, 0.0005)); q, cap = bulb("bulbs", (0, ym, z0 + 0.030), (0, 0, 1), 0.98, 18, "candle"); p += [cap, turned("socket", [(0, z0 + 0.0005), (0.0145, z0 + 0.0008), (0.0145, z0 + 0.0170), (0.0130, z0 + 0.0180)], "plastic-black-satin", 20)]; place(p[-1], (0, ym, 0))
    fuse("lantern", p); fuse("panes", g); q.name = "bulbs"
