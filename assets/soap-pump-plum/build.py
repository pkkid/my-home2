"""Hand soap in a square plum bottle with sloped shoulders, a gold ring, a white pump, and an invented label."""
from bl.common import *
from bathkit import *

from pump import *


def build():
    a = 0.0575; R = [(a - 0.010, 0.0, 0.006), (a - 0.002, 0.0008, 0.007), (a, 0.0035, 0.0075), (a, 0.092, 0.0075), (a - 0.002, 0.0970, 0.0085), (a - 0.013, 0.1060, 0.011), (a - 0.0215, 0.1125, 0.0145), (0.0310, 0.1150, 0.0154), (0.0300, 0.1175, 0.0149)]; b = stack("glass", [(rrect(w, w, r, 5), z) for w, z, r in R], "glass-soap-plum", role="dynamic", angle=40)
    ring = turned("ring", [(0.0150, 0.1165), (0.0163, 0.1168), (0.0163, 0.1205), (0.0150, 0.1208)], "metal-brass-polished", segments=36); fuse("bottle", [b, ring, tag("label", -a / 2, 0.016, 0.086, 0.0205, 0, "label-soap-plum")], "dynamic"); cap = turned("cap", [(0.0140, 0.1200), (0.0157, 0.1204), (0.0157, 0.1345), (0.0148, 0.1362), (0.0100, 0.1372), (0.0070, 0.1400), (0.0064, 0.1460), (0.0060, 0.1500)], "plastic-white", segments=32)
    line = spline([(0, 0.0125, 0.1520), (0, 0.004, 0.1555), (0, -0.010, 0.1562), (0, -0.024, 0.1545), (0, -0.0345, 0.1520), (0, -0.0400, 0.1490)], 14, closed=False); head = sweep("head", line, [oval(q, h, 18, p=2.6) for q, h in zip(np.interp(np.linspace(0, 1, 14), [0, 0.08, 0.35, 0.7, 1], [0.006, 0.0125, 0.0165, 0.0095, 0.0048]), np.interp(np.linspace(0, 1, 14), [0, 0.08, 0.35, 0.7, 1], [0.003, 0.0052, 0.0062, 0.0046, 0.0032]))], "plastic-white", angle=70); head.name = "pump"; cap.name = "collar"; place(head, turn=15)
