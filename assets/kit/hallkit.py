"""Parts shared by the entry rooms' furniture, lights, and small wall hardware: boards with their own grain, turned and extruded parts, thin cloth, leaves, bulbs."""
import math, random
import bmesh, bpy
from mathutils import Matrix, Vector, noise
from bl.common import *
from shapes import (Leaves, bend, board, corner_path, cushion_box, extrude, finish, fuse, grain, hoop, mitred, outline, pane, place, prism, ribbon, rod,
    screw, sheet, shift_uv, stone)


def turned(name, profile, mat, segments=48, around=False, angle=35, **kw):
    """lathe() with texture coordinates in meters that run around the piece."""
    o = lathe(name, profile, mat, segments=segments, **kw); me = o.data; su, sv = material_spec(mat).get("size_m", [1, 1]); uv = me.uv_layers.new(name="UVMap"); R = max(r for r, _ in profile); s = 0; d = []
    for i, (r, z) in enumerate(profile): s += math.dist(profile[i - 1], (r, z)) if i else 0; d.append((r, z, s))
    for p in me.polygons:
        a0 = math.atan2(p.center.y, p.center.x)
        for l in p.loop_indices:
            v = me.vertices[me.loops[l].vertex_index].co; r = math.hypot(v.x, v.y); a = math.atan2(v.y, v.x) if r > 1e-6 else a0; a = a0 + (a - a0 + math.pi) % (2 * math.pi) - math.pi; t = min(d, key=lambda q: abs(q[0] - r) + abs(q[1] - v.z))[2]
            a, b = a * R * 0.85, t; uv.data[l].uv = (b / su, a / sv) if around else (a / su, b / sv)
    smooth(o, angle); return o


def bulb(name, at, toward=(0, 0, 1), size=1.0, segments=20, shape="round"):
    """A lit bulb and its metal cap. `at` is where the glass meets the metal."""
    p = {"round": [(12.6, -2), (13.0, 2), (15.4, 11), (20.0, 23), (25.6, 36), (29.0, 47), (30.0, 56), (28.8, 65), (24.6, 74), (17.0, 81.5), (8.4, 85.6), (0, 86.6)],
         "candle": [(11.0, -2), (12.0, 3), (14.5, 12), (17.0, 22), (17.8, 32), (16.8, 44), (13.6, 57), (9.0, 69), (4.6, 78), (1.6, 83), (0, 84)]}[shape]
    g = lathe(name, [(r * size / 1000, z * size / 1000) for r, z in p], "bulb-warm", segments=segments, role="light"); place(g, at, toward)
    s = turned(name + "-cap", [(0.0110 * size, -0.014 * size), (0.0132 * size, -0.011 * size), (0.0132 * size, 0.0004), (0.0126 * size, 0.0012)], "metal-aluminum-satin", segments=segments, role="dynamic"); return g, place(s, at, toward)
