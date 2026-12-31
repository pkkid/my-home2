"""Farm table: a dark top of glued planks on cream white board legs that lean out both ways, joined by a low rail at each end and a long stretcher."""
from bl.common import *
from tablekit import *


def build():
    T = 0.040; H = 0.760; W = "paint-furniture-white"; fuse("top", [slab("top", rounded([(-0.61, -0.435), (0.61, -0.435), (0.61, 0.435), (-0.61, 0.435)], 0.006, 2), H - T, H, "wood-chestnut-dark", edge=0.004, strips=[-0.291, -0.148, 0.001, 0.139, 0.294], seed=12)])
    parts = []; z = H - T; top, foot = Vector((0.372, 0.270)), Vector((0.420, 0.372)); at = lambda h: foot.lerp(top, h / z)
    for sx in (-1, 1):
        for sy in (-1, 1): parts.append(ground(bar("leg", [(sx * foot.x, sy * foot.y, 0), (sx * at(0.3).x, sy * at(0.3).y, 0.3), (sx * top.x, sy * top.y, z)], 0.082, 0.044, W, r=0.004, ease=0.0015, seed=sx + 3 * sy)))
        p = at(0.215); parts.append(board("rail", (sx * p.x - 0.014, -p.y + 0.012, 0.182), (sx * p.x + 0.014, p.y - 0.012, 0.248), W, "y", 4 + sx, bevel=0.003)); q = at(z - 0.030); parts.append(board("cleat", (sx * q.x - 0.036, -0.355, z - 0.042), (sx * q.x + 0.036, 0.355, z), W, "y", 9 + sx, bevel=0.003))
    p = at(0.215); parts.append(board("stretcher", (-p.x + 0.010, -0.014, 0.186), (p.x - 0.010, 0.014, 0.244), W, "x", 7, bevel=0.003))
    for sx in (-1, 1):
        for sy in (-1, 1): p = at(0.215); n = Vector((0, sy, 0)); parts.append(place(lathe("bolt", [(0, 0.0030), (0.0045, 0.0028), (0.0075, 0.0012), (0.0080, 0)], W, segments=12), (sx * p.x, sy * (p.y + 0.0216), 0.215), (0, sy, 0.13)))
    fuse("base", parts)
