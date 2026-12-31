"""Two black wall buttons for the overhead doors, side by side, each an object of its own with a big push plate, a small amber light, and a dark readout. No maker's name."""
from garagekit import *


def build():
    kw = dict(role="dynamic"); B, G = "plastic-black-satin", "plastic-black-gloss"; h2 = 0.0575
    for x, side in ((-0.0575, "left"), (0.0575, "right")):
        p = []
        p.append(plate(rrect(x - 0.0425, -h2, x + 0.0425, h2, 0.009, 6), 0.019, B, 0.0030, "xz", -0.019, segments=3, **kw)); p.append(plate(rrect(x - 0.0350, -0.0500, x + 0.0350, 0.0505, 0.006, 5), 0.0018, G, 0.0008, "xz", -0.0207, **kw))
        p.append(plate(rrect(x - 0.0320, 0.0020, x + 0.0320, 0.0470, 0.005, 5), 0.0036, B, 0.0016, "xz", -0.0240, segments=3, **kw)); p.append(plate(rrect(x - 0.0075, 0.0215, x + 0.0075, 0.0285, 0.003, 4), 0.0009, "bead-amber", 0.0003, "xz", -0.0247, **kw))
        p.append(plate(rrect(x - 0.0150, -0.0180, x + 0.0150, -0.0060, 0.0015, 3), 0.0009, "lcd-green-dark", 0.0003, "xz", -0.0214, **kw))
        for s in (-1, 1): p.append(plate(rrect(x + s * 0.0175 - 0.0115, -0.0420, x + s * 0.0175 + 0.0115, -0.0290, 0.0030, 4), 0.0018, B, 0.0008, "xz", -0.0223, **kw))
        fuse(f"button-{side}", p, "dynamic")
