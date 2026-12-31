"""Two frameless mirror panels side by side, held by clear clips."""
from lowerkit import *


def build():
    W, H, t = 0.762, 1.067, 0.006; b = []; c = []
    for k in (-1, 0):
        x0, x1 = k * W + 0.0008, (k + 1) * W - 0.0008; b.append(box("edge", (x0, -t, -H / 2), (x1, 0, H / 2), "glass-edge-aqua", 0.0008)); o = pane(f"mirror-{k + 2}", [(x0 + 0.001, -t - 0.0002, -H / 2 + 0.001), (x1 - 0.001, -t - 0.0002, -H / 2 + 0.001), (x1 - 0.001, -t - 0.0002, H / 2 - 0.001), (x0 + 0.001, -t - 0.0002, H / 2 - 0.001)], "mirror-silver", "mirror")
        for f in (0.2, 0.8):
            for z in (-1, 1): x = x0 + (x1 - x0) * f; c.append(box("clip", (x - 0.009, -0.0110, z * (H / 2 - 0.007)), (x + 0.009, -0.0068, z * H / 2), "plastic-bracket-clear", 0.001, role="dynamic")); c += screw((x, -0.0108, z * (H / 2 - 0.0035)), (0, -1, 0), 0.0030, "metal-nickel")
    fuse("panels", b); fuse("clips", c)
