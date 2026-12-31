"""Six sided lantern in dark bronze that stands on a curled arm: a tapered cage, a bell roof with a knob, clear glass, and one candle bulb."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "outside-kit"))
from outsidekit import *


M = "powder-bronze-outdoor"


def build():
    y = -0.125; ring = lambda r, z: [V((r * math.cos(math.radians(60 * k + 30)), y + r * math.sin(math.radians(60 * k + 30)), z)) for k in range(6)]; a, b = ring(0.052, -0.075), ring(0.074, 0.070); p = [plate("back", 0.105, 0.20, 0.014, M, r=0.03, at=(0, -0.045), corner=6)]
    p += [rod("bar", [u, v], 0.0038, M, 8) for u, v in zip(a, b)]; p += [rod("ring", q, 0.0050, M, 8, closed=True) for q in (a, b)]
    p.append(place(turned("roof", [(0.082, 0.068), (0.084, 0.073), (0.070, 0.080), (0.046, 0.098), (0.030, 0.122), (0.018, 0.128), (0.018, 0.134), (0.008, 0.138), (0.011, 0.147), (0.008, 0.156), (0, 0.158)], M, 36), (0, y, 0))); p.append(place(turned("under", [(0, 0.069), (0.082, 0.068)], M, 36), (0, y, 0)))
    p.append(place(turned("base", [(0, -0.128), (0.007, -0.124), (0.010, -0.114), (0.006, -0.106), (0.012, -0.100), (0.030, -0.092), (0.054, -0.082), (0.054, -0.074), (0, -0.073)], M, 36), (0, y, 0)))
    p.append(rod("arm", bend([(0, -0.012, -0.055), (0, -0.040, -0.115), (0, -0.090, -0.140), (0, -0.122, -0.120), (0, y, -0.100)], 5), 0.0070, M, 10)); p.append(rod("curl", bend([(0, -0.012, -0.120), (0, -0.030, -0.150), (0, -0.056, -0.150), (0, -0.060, -0.126), (0, -0.044, -0.122)], 5), 0.0045, M, 8))
    g = [pane("glass", [a[k], a[(k + 1) % 6], b[(k + 1) % 6], b[k]]) for k in range(6)]; p.append(place(turned("socket", [(0, 0), (0.014, 0), (0.014, 0.034), (0.011, 0.037), (0, 0.037)], "plastic-black-satin", 18), (0, y, -0.074))); q, cap = bulb("bulbs", (0, y, -0.025), size=0.95, segments=18, shape="candle"); p.append(cap)
    o = [fuse("lantern", p), fuse("panes", g), q]; settle(o)
