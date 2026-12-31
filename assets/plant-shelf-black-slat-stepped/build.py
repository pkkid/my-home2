"""The same black slatted plant stand in two bays: the left one ends at 0.75, the right one at 0.91."""
from bl.common import *
from tablekit import *


M = "paint-black-wood"; P = 0.027                              # the posts are square


def tier(parts, x0, x1, y0, y1, z, seed):
    """One shelf: a flat rail on both sides between front and back post, slats across them."""
    for k, x in enumerate((x0, x1)): parts.append(board("rail", (x - 0.007, y0 + P / 2 - 0.001, z - 0.040), (x + 0.007, y1 - P / 2 + 0.001, z - 0.0085), M, "y", seed + k, bevel=0.0012))
    n = 8; w = 0.026; a, b = y0 - P / 2 + 0.002, y1 + P / 2 - 0.002; gap = (b - a - n * w) / (n - 1)
    for i in range(n):
        y = a + i * (w + gap); inside = y + w > y0 + P / 2 - 0.002 and y < y1 - P / 2 + 0.002; e = P / 2 - 0.001 if inside else -P / 2 + 0.001
        parts.append(board("slat", (x0 - e, y, z - 0.009), (x1 + e, y + w, z), M, "x", seed * 3 + i, bevel=0.0012))


def post(parts, x, y, h, seed): parts.append(bar("post", [(x, y, 0), (x, y, h)], P, P, M, r=0.002, ease=0.0012, seed=seed))


def build():
    parts = []; Y = 0.170 - P / 2; A, B, C = -0.290 + P / 2, 0.026, 0.290 - P / 2
    for sy in (-1, 1): post(parts, A, sy * Y, 0.741, 1 + sy); post(parts, B, sy * Y, 0.901, 5 + sy); post(parts, C, sy * Y, 0.901, 9 + sy)
    for k, z in enumerate((0.19, 0.47)): tier(parts, A, B, -Y, Y, z, 11 + 7 * k)
    for k, z in enumerate((0.35, 0.63)): tier(parts, B, C, -Y, Y, z, 31 + 7 * k)
    n = 8; w = 0.032; gap = (0.34 - n * w) / (n - 1)
    for x0, x1, z in ((-0.290, B - P / 2, 0.750), (B - P / 2, 0.290, 0.910)):
        for i in range(n): parts.append(board("slat", (x0, -0.170 + i * (w + gap), z - 0.009), (x1, -0.170 + i * (w + gap) + w, z), M, "x", int(z * 100) + i, bevel=0.0012))
    for x, z in ((A, 0.741), (B, 0.901), (C, 0.901)): parts.append(board("rail", (x - 0.007, -Y + P / 2 - 0.001, z - 0.039), (x + 0.007, Y - P / 2 + 0.001, z), M, "y", 90, bevel=0.0012))
    for x, zs in ((-0.290, (0.168, 0.448)), (0.290, (0.328, 0.608))):
        for z in zs: parts += [screw((x, sy * Y, z), (1 if x > 0 else -1, 0, 0), 0.0032) for sy in (-1, 1)]
    fuse("shelf", parts)
