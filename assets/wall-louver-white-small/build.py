"""Small square wall louver, white, with three closed flaps. The back is at y=0, the origin in the middle."""
from bl.common import *
from porchkit import *


def build():
    m = "enamel-white-outdoor"; h = 0.0750; p = [mitred("frame", [(0, 0), (0, 0.0120), (0.0015, 0.0145), (0.0110, 0.0165), (0.0125, 0.0155), (0.0130, 0.0)], h, h, m), box("back", (-h + 0.012, -0.0030, -h + 0.012), (h - 0.012, -0.0005, h - 0.012), "plastic-black-matte", 0)]; a = h - 0.0135; s = 2 * a / 3
    for k in range(3): z = a - k * s; p.append(slab("flap", [(-0.0070, z - 0.0005), (-0.0095, z), (-0.0110, z - 0.004), (-0.0215, z - s - 0.0010), (-0.0200, z - s - 0.0025), (-0.0180, z - s)], -a + 0.0008, a - 0.0008, m, (1, 0, 0), k, bevel=0.0005))
    fuse("vent", p)
