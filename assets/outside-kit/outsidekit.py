"""Helpers for the small things on the outside walls of the house: lamps, vents, boxes, and pipes."""
import math, random
from bl.common import *
from porchkit import *
from shapes import *

V = Vector


def settle(objs, wall=True):
    """Moves all parts together: on a wall the back goes to y=0 and the middle of it to the origin, on a floor the middle of the footprint."""
    P = [o.matrix_world @ v.co for o in objs for v in o.data.vertices]; lo = [min(p[i] for p in P) for i in range(3)]; hi = [max(p[i] for p in P) for i in range(3)]
    d = V((-(lo[0] + hi[0]) / 2, -hi[1] if wall else -(lo[1] + hi[1]) / 2, -(lo[2] + hi[2]) / 2 if wall else -lo[2]))
    for o in objs: o.data.transform(Matrix.Translation(d)); o.data.update()
    print("SIZE", [round(hi[i] - lo[i], 4) for i in range(3)], "MOVED", [round(v, 4) for v in d]); return d


def plate(name, w, h, d, mat, r=0.004, at=(0, 0), y=0.0, corner=3, role="dynamic"):
    """A flat box on the wall, w wide, h high, d deep, with soft front edges."""
    return prism(name, [(y, w / 2, h / 2, r), (y + d - min(d * 0.4, 0.004), w / 2, h / 2, r), (y + d, w / 2 - min(d * 0.4, 0.004), h / 2 - min(d * 0.4, 0.004), r)], mat, wall=True, center=at, corner=corner, role=role)


def tube(name, points, r, mat, seg=20, open_at=None):
    """A plastic pipe with sockets where it bends. Its end is open and dark inside."""
    P = [V(p) for p in points]; o = [rod(name, P, r, mat, seg)]; world_uv(o[0])
    if open_at:
        d = (P[-1] - P[-2]).normalized(); o.append(place(turned("lip", [(r * 0.86, -0.001), (r * 0.86, 0.004), (r, 0.004), (r, -0.001)], mat, seg), P[-1], d)); o.append(place(turned("dark", [(r * 0.87, 0.0012), (0, 0.0012)], "plastic-black-matte", seg), P[-1], d))
    return o


def elbow(a, corner, b, rad, steps=8):
    """Points of a round bend: from a toward the corner, then toward b."""
    a, c, b = V(a), V(corner), V(b); u, w = (a - c).normalized(), (b - c).normalized(); p, q = c + u * rad, c + w * rad; m = p + q - c if abs(u.dot(w)) < 0.01 else c
    return [a] + [(p * (1 - t) ** 2 + c * 2 * t * (1 - t) + q * t * t) if abs(u.dot(w)) > 0.01 else m - w * rad * math.cos(t * math.pi / 2) - u * rad * math.sin(t * math.pi / 2) for t in (i / steps for i in range(steps + 1))] + [b]


def corner_rods(name, w, d, y, z0, z1, t, mat): return [box(name, (sx * w - t / 2, y + sy * d - t / 2, z0), (sx * w + t / 2, y + sy * d + t / 2, z1), mat, 0.001, role="dynamic") for sx in (-1, 1) for sy in (-1, 1)]
