"""Gray service pipe for the wall above the meter: a tube with one threaded coupling and four straps, long enough to end inside the roof edge. The back is at y=0, the origin at the lower end."""
from bl.common import *
from porchkit import *


def build():
    g, y, L = "enamel-gray-outdoor", -0.045, 2.76; p = [turned("pipe", [(0.0242, 0.0), (0.0242, L)], g, 28), turned("coupling", [(0.0242, 0.590), (0.0275, 0.592), (0.0285, 0.596), (0.0285, 0.650), (0.0275, 0.654), (0.0242, 0.656)], "metal-black-powder", 28)]
    for o in p: place(o, (0, y, 0))
    for z in (0.22, 1.10, 1.90, 2.55):
        P = [(-0.048, -0.0012, z), (-0.031, -0.0014, z), (-0.0262, -0.008, z), (-0.0258, y, z)] + [(0.0258 * math.cos(a), y + 0.0258 * math.sin(a), z) for a in (math.radians(180 + 20 * k) for k in range(1, 9))] + [(0.0258, y, z), (0.0262, -0.008, z), (0.031, -0.0014, z), (0.048, -0.0012, z)]; p.append(ribbon("strap", P, 0.022, 0.0020, "steel-galvanized", up=(0, 0, 1), bevel=0.0004))
        for s in (-1, 1): p += screw((s * 0.0400, -0.0024, z), (0, -1, 0), 0.0042, "steel-galvanized", cross=True, role="shell")
    fuse("conduit", p)
