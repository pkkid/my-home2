"""Small plant stand of black painted slats: four square posts, three slatted shelves."""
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
    parts = []; X, Y = 0.170 - P / 2, 0.160 - P / 2
    for sx in (-1, 1):
        for sy in (-1, 1): post(parts, sx * X, sy * Y, 0.891, sx + 3 * sy)
    for k, z in enumerate((0.28, 0.58)): tier(parts, -X, X, -Y, Y, z, 11 + 7 * k)
    n = 8; w = 0.030; gap = (0.32 - n * w) / (n - 1)           # the top lies on the posts
    for i in range(n): parts.append(board("slat", (-0.170, -0.160 + i * (w + gap), 0.891), (0.170, -0.160 + i * (w + gap) + w, 0.900), M, "x", 60 + i, bevel=0.0012))
    for x in (-X, X): parts.append(board("rail", (x - 0.007, -Y + P / 2 - 0.001, 0.852), (x + 0.007, Y - P / 2 + 0.001, 0.891), M, "y", 90, bevel=0.0012))
    for sx in (-1, 1):
        for z in (0.558, 0.258): parts += [screw((sx * 0.170, sy * Y, z), (sx, 0, 0), 0.0032) for sy in (-1, 1)]
    fuse("shelf", parts)
