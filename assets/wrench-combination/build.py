"""A combination wrench that hangs on two peg hooks, open jaw up. The origin is the middle between the hooks, where they meet the pegboard. The hooks stay, the wrench can be taken."""
from famkit import *
from board import hook


def build():
    S, y = "steel-brushed", -0.017; fuse("hooks", hook(-0.0127, 0.026) + hook(0.0127, 0.026))
    jaw = [(-0.0068, -0.012), (-0.0068, 0.0135), (-0.0125, 0.0165), (-0.0185, 0.0100), (-0.0215, -0.0020), (-0.0190, -0.0150), (-0.0110, -0.0250), (-0.0062, -0.0330), (0.0062, -0.0330), (0.0110, -0.0250), (0.0190, -0.0150), (0.0215, -0.0020), (0.0185, 0.0100), (0.0125, 0.0165), (0.0068, 0.0135), (0.0068, -0.012)]
    P = [slab("jaw", [(a, -b) for a, b in jaw[::-1]], -0.0036, 0.0036, S, edge=0.0010)]; P[0].data.transform(Matrix.Translation((0, y, 0)) @ Matrix.Rotation(math.radians(90), 4, "X") @ Matrix.Scale(-1, 4, (0, 1, 0))); P[0].data.flip_normals()
    P.append(bar("shank", [(0, y, z) for z in (-0.028, -0.045, -0.100, -0.165, -0.186)], [0.0125, 0.0105, 0.0098, 0.0108, 0.0125], [0.0062, 0.0050, 0.0048, 0.0050, 0.0062], S, r=0.0020))
    n = 24; ring = [[(r * math.cos(a), y + q, -0.1975 + r * math.sin(a)) for r, q in ((0.0088, -0.0040), (0.0145, -0.0044), (0.0155, -0.0030), (0.0155, 0.0030), (0.0145, 0.0044), (0.0088, 0.0040))] for a in (2 * math.pi * k / n for k in range(n))]
    P.append(loft("ring", ring, S, closed=True, caps=False)); o = fuse("wrench", P); o["role"] = "dynamic"
