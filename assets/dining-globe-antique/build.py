"""Antique floor globe: an ivory and ochre ball in a dark meridian arm, on a turned stand of dark wood with three feet."""
from shapes import *

R, TILT, TURN, FACING = 0.160, math.radians(23.4), math.radians(30), -20; C = Vector((0, 0, 0.770))


def build():
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); NU, NV = 64, 32
    def at(i, j): lon, lat = math.radians(-180 + 360 * i / NU - FACING), math.radians(-90 + 180 * j / NV); return Vector((R * math.sin(lon) * math.cos(lat), -R * math.cos(lon) * math.cos(lat), R * math.sin(lat)))
    grid = {(i, j): bm.verts.new(at(i, j)) for j in range(1, NV) for i in range(NU)}; s, n = bm.verts.new((0, 0, -R)), bm.verts.new((0, 0, R))
    for i in range(NU):
        for j in range(NV):
            c = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            if j == 0: c = [(i + .5, 0), (i + 1, 1), (i, 1)]
            if j == NV - 1: c = [(i, j), (i + 1, j), (i + .5, NV)]
            f = bm.faces.new([s if q == 0 else n if q == NV else grid[p % NU, q] for p, q in c])
            for l, (p, q) in zip(f.loops, c): l[uv].uv = (p / NU, q / NV)
    tilt = Matrix.Rotation(TURN, 4, "Z") @ Matrix.Rotation(TILT, 4, "Y"); bm.transform(tilt); me = bpy.data.meshes.new("globe-ball"); bm.to_mesh(me); bm.free(); ball = add("globe-ball", me, "dining-globe-antique", role="dynamic"); smooth(ball, 180); ball.location = C
    M, W = "metal-bronze-dark", "wood-cherry-dark"; p = []
    arc = [C + tilt @ Vector(((R + 0.013) * math.sin(a), 0, (R + 0.013) * math.cos(a))) for a in (math.radians(-6 + 192 * k / 40) for k in range(41))]; p.append(rod("arm", arc, 0.0055, M, 10))
    for sgn in (-1, 1): a = C + tilt @ Vector((0, 0, sgn * (R - 0.001))); b = C + tilt @ Vector((0, 0, sgn * (R + 0.022))); p.append(rod("pin", [a, b], 0.0045, M, 10))
    low = min(arc, key=lambda v: v.z); p.append(rod("neck", [(0, 0, 0.560), (low.x * 0.5, low.y * 0.5, 0.575), (low.x, low.y, low.z)], 0.009, M, 12))
    p.append(turned("column", [(0, 0.115), (0.020, 0.115), (0.034, 0.130), (0.034, 0.185), (0.022, 0.200), (0.030, 0.215), (0.036, 0.260), (0.026, 0.330), (0.017, 0.410), (0.016, 0.470), (0.026, 0.485), (0.018, 0.500), (0.030, 0.530), (0.036, 0.548), (0.030, 0.560), (0, 0.563)], W, 32, around=True))
    for k in range(3):
        a = math.tau * k / 3 + 0.3; c, q = math.cos(a), math.sin(a); f = bar("foot", [(r * c, r * q, z) for r, z in smooth_line([(0.018, 0.160), (0.070, 0.152), (0.120, 0.090), (0.155, 0.030), (0.185, 0.013)], 12)], [0.026 - 0.006 * i / 12 for i in range(13)], [0.044 - 0.020 * i / 12 for i in range(13)], W, across=(-q, c, 0), r=0.005, seed=k); lo = min(v.co.z for v in f.data.vertices)
        for v in f.data.vertices: v.co.z -= lo * max(0, 1 - v.co.z / 0.12)
        p.append(f)
    for o in p: o["role"] = "shell"
    fuse("stand", p)
