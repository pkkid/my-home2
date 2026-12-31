"""Shower handle: a round domed plate, a stout stepped hub, and one short lever with a rounded end. Wall at y=0.03, z=0 is the lowest edge of the plate."""
from bl.common import *
from bathkit import *

C = "metal-chrome-polished"


def build():
    at, d = (0, 0, 0.075), (0, -1, 0); plate = turned("plate", [(0.0750, 0), (0.0750, 0.0022), (0.0738, 0.0040), (0.0700, 0.0054), (0.0560, 0.0084), (0.0420, 0.0104), (0.0395, 0.0112), (0.0385, 0.0132), (0.0365, 0.0145), (0.0300, 0.0150)], C, segments=64, at=at, toward=d)
    hub = turned("hub", [(0.0300, 0.0140), (0.0290, 0.0200), (0.0262, 0.0270), (0.0240, 0.0310), (0.0236, 0.0330), (0.0246, 0.0340)], C, segments=44, at=at, toward=d); fuse("body", [plate, hub], "dynamic")
    grip = turned("grip", [(0.0215, 0.0330), (0.0240, 0.0345), (0.0246, 0.0365), (0.0240, 0.0385), (0.0222, 0.0392), (0.0218, 0.0410), (0.0230, 0.0422), (0.0234, 0.0470), (0.0230, 0.0560), (0.0220, 0.0580), (0.0222, 0.0596), (0.0212, 0.0625), (0.0165, 0.0650), (0.0080, 0.0662), (0, 0.0664)], C, segments=44, at=at, toward=d)
    arm = turned("arm", [(0.0052, 0.0180), (0.0056, 0.0300), (0.0066, 0.0360), (0.0052, 0.0385), (0.0056, 0.0420), (0.0074, 0.0490), (0.0084, 0.0570), (0.0080, 0.0630), (0.0056, 0.0675), (0, 0.0690)], C, segments=20, at=(0, -0.0490, 0.075), toward=(0.0, -0.18, -1)); pivot(fuse("lever", [grip, arm], "dynamic"), at)
    shift(y=0.030)
