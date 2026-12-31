"""Black wall holder for brooms: a long housing with three spring grips and two fold-down hooks. Back at y=0.04."""
from bl.common import *
from bathkit import *

M, R = "plastic-black-satin", "rubber-black"


def build():
    W = 0.250; B = 0.040; plate = panel("plate", W, 0.066, [(0, 0, 0.010), (0, 0.0060, 0.010), (0.0010, 0.0084, 0.010), (0.0035, 0.0095, 0.009)], M, at=(0, B, 0.045), corner=5); parts = [plate]
    for x in (-0.078, 0.0, 0.078):                         # two cheeks, and between them two ribbed rollers that swing upward
        for s in (-1, 1):
            c = x + s * 0.0265; k = loft("cheek", [[(c + s * a, y, z) for y, z in ((B - 0.008, 0.020), (0.004, 0.020), (-0.014, 0.026), (-0.022, 0.036), (-0.022, 0.048), (-0.014, 0.060), (0.004, 0.068), (B - 0.008, 0.070))] for a in (-0.0030, 0.0030)], M, first=True, last=True, flat=True, angle=30, role="dynamic"); harden(k, 30); world_uv(k); parts.append(k); parts.append(turned("roller", [(0, -0.0290), (0.0080, -0.0290)] + [(0.0098 - 0.0012 * (i % 2), -0.0280 + i * 0.0035) for i in range(17)] + [(0.0080, 0.0290), (0, 0.0290)], R, segments=16, at=(x + s * 0.0135, 0.0060, 0.0400 + 0.004), toward=(s * 0.18, -1, 0.0)))
    for x in (-0.039, 0.039): parts += [rod("hook", spline([(x, B - 0.008, 0.030), (x, 0.0180, 0.0240), (x, 0.0020, 0.0100), (x, -0.0140, 0.0040), (x, -0.0280, 0.0080), (x, -0.0330, 0.0190)], 16, closed=False), 0.0036, M, 12), box("mount", (x - 0.0060, B - 0.0160, 0.0220), (x + 0.0060, B - 0.0080, 0.0400), M, bevel=0.0015)]
    parts += [turned("screw", [(0.0040, 0), (0.0034, 0.0012), (0, 0.0020)], "metal-nickel", segments=12, at=(s * (W / 2 - 0.010), B - 0.0095, 0.045), toward=(0, -1, 0)) for s in (-1, 1)]; fuse("holder", parts, "dynamic")
