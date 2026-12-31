"""A shallow bronze soap dish that hangs on the wall at a short arm. The wall is at y=0, z=0 is the lowest point, and soap lies at z=0.0265, 0.070 in front of the wall."""
from bl.common import *
from bathkit import *

M = "metal-bronze-dark"


def build():
    c = lambda a, b: oval(a, b, 44, 0, -0.070, p=2.3); R = [(c(0.010, 0.007), 0.0240), (c(0.030, 0.021), 0.0240), (c(0.044, 0.032), 0.0246), (c(0.0525, 0.0405), 0.0275), (c(0.0572, 0.0452), 0.0330), (c(0.0590, 0.0470), 0.0385), (c(0.0600, 0.0480), 0.0398), (c(0.0610, 0.0490), 0.0390), (c(0.0606, 0.0486), 0.0372), (c(0.0588, 0.0468), 0.0318), (c(0.0545, 0.0425), 0.0258), (c(0.0455, 0.0335), 0.0222), (c(0.030, 0.021), 0.0212), (c(0.010, 0.007), 0.0212)]
    dish = stack("dish", R, M, role="dynamic", angle=60); parts = [dish] + [turned("ridge", [(0.0016, -0.026), (0.0020, 0.0), (0.0016, 0.026)], M, segments=8, at=(x, -0.070, 0.0246), toward=(0, 1, 0)) for x in (-0.026, -0.013, 0.0, 0.013, 0.026)]
    parts.append(turned("flange", [(0.0260, 0.0), (0.0260, 0.0025), (0.0245, 0.0045), (0.0170, 0.0062), (0.0110, 0.0085), (0.0085, 0.0120), (0.0080, 0.0170)], M, segments=32, at=(0, 0, 0.0260), toward=(0, -1, 0)))
    parts.append(rod("arm", spline([(0, -0.012, 0.0260), (0, -0.024, 0.0245), (0, -0.040, 0.0185), (0, -0.056, 0.0168), (0, -0.070, 0.0190)], 12, closed=False), 0.0062, M, 12)); parts.append(turned("cup", [(0, -0.0010), (0.0085, 0.0), (0.0110, 0.0030), (0.0120, 0.0060)], M, segments=20, at=(0, -0.070, 0.0155))); fuse("holder", parts, "dynamic")
