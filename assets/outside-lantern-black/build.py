"""Slim black box lantern on a tall back plate: clear glass on three sides, a flat roof, and one candle bulb."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "outside-kit"))
from outsidekit import *


M = "metal-black-powder"


def build():
    w, d, y = 0.058, 0.050, -0.088; z0, z1 = -0.150, 0.125; t = 0.012; p = [plate("back", 0.105, 0.36, 0.012, M)]
    p += corner_rods("post", w, d, y, z0, z1, t, M)
    for z in (z0, z1):
        for s in (-1, 1): p.append(box("rail", (-w, y + s * d - t / 2, z - 0.006), (w, y + s * d + t / 2, z + 0.006), M, 0.001, role="dynamic")); p.append(box("rail", (s * w - t / 2, y - d, z - 0.006), (s * w + t / 2, y + d, z + 0.006), M, 0.001, role="dynamic"))
    p.append(prism("roof", [(z1 + 0.004, 0.069, 0.061, 0.002), (z1 + 0.012, 0.069, 0.061, 0.002), (z1 + 0.016, 0.066, 0.058, 0.002)], M, center=(0, y), role="dynamic")); p.append(prism("cap", [(z1 + 0.015, 0.030, 0.026, 0.002), (z1 + 0.034, 0.030, 0.026, 0.002), (z1 + 0.037, 0.027, 0.023, 0.002)], M, center=(0, y), role="dynamic"))
    p.append(box("floor", (-w, y - d, z0 - 0.003), (w, y + d, z0 + 0.001), M, 0, role="dynamic")); [p.append(box("arm", (-0.012, y + d - 0.002, z - 0.008), (0.012, -0.010, z + 0.008), M, 0.0015, role="dynamic")) for z in (0.09, -0.12)]
    g = [pane("glass", [(-w, y - d, z0), (w, y - d, z0), (w, y - d, z1), (-w, y - d, z1)])] + [pane("glass", [(s * w, y + s * d, z0), (s * w, y - s * d, z0), (s * w, y - s * d, z1), (s * w, y + s * d, z1)]) for s in (1, -1)]
    p.append(place(turned("socket", [(0, 0), (0.016, 0), (0.016, 0.055), (0.0125, 0.058), (0, 0.058)], "plastic-black-satin", 20), (0, y, z0))); q, cap = bulb("bulbs", (0, y, z0 + 0.072), size=1.15, segments=18, shape="candle"); p.append(cap)
    o = [fuse("lantern", p), fuse("panes", g), q]; settle(o)
