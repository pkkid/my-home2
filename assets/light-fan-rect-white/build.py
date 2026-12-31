"""Exhaust fan with a light in the hall bath ceiling: a white cover with a sloped edge, and a louvered opening with the lit lens behind its middle. Ceiling at z=0."""
from bl.common import *
from bathkit import *

P = "plastic-white"; W, D = 0.300, 0.250; OW, OD = 0.226, 0.112


def build():
    n = 4; R = [(W, D, 0.012, 0), (W, D, 0.012, -0.0040), (W - 0.002, D - 0.002, 0.012, -0.0060), (W - 0.007, D - 0.007, 0.011, -0.0075), (W - 0.044, D - 0.062, 0.010, -0.0190), (W - 0.050, D - 0.068, 0.010, -0.0198), (OW + 0.006, OD + 0.006, 0.006, -0.0202), (OW + 0.002, OD + 0.002, 0.005, -0.0194), (OW, OD, 0.005, -0.0170), (OW, OD, 0.005, -0.0040)]; o = loft("cover", [lay(rrect(w, d, r, n), z) for w, d, r, z in R], P, angle=30)
    if sum(p.normal.z * p.area for p in o.data.polygons) > 0: o.data.flip_normals()
    harden(o, 30); world_uv(o); fins = []; k = 26
    for i in range(k): x = -OW / 2 + OW * (i + 0.5) / k; fins.append(box("fin", (x - 0.0011, -OD / 2 - 0.001, -0.0196), (x + 0.0011, OD / 2 + 0.001, -0.0105), P, bevel=0.0005))
    fins.append(box("rail", (-OW / 2, -0.0018, -0.0150), (OW / 2, 0.0018, -0.0100), P, bevel=0)); back = [box("back", (s * OW / 2, -OD / 2, -0.0052), (s * 0.0660, OD / 2, -0.0040), "rubber-black", bevel=0) for s in (-1, 1)]; wall = [box("wall", (s * 0.0660 - 0.0012, -OD / 2, -0.0104), (s * 0.0660 + 0.0012, OD / 2, -0.0030), P, bevel=0) for s in (-1, 1)]
    fuse("cover", [o] + fins + back + wall); lens = box("bulb", (-0.0648, -OD / 2 + 0.0005, -0.0085), (0.0648, OD / 2 - 0.0005, -0.0040), "bulb-warm", bevel=0.001, role="light")
