"""Desk globe: a glossy ball on a tilted silver half ring and a thick round foot of clear acrylic on a steel plate. The ball turns on its own axis."""
import math
import bmesh, bpy
from mathutils import Matrix, Vector
from bl.common import *
R, TILT, TURN, FACING = .1395, math.radians(23.4), math.radians(145), 36  # ball radius, tilt of the axis, where the pole leans (away from the room, as in the video), and the longitude under it that puts South America in view
C = Vector((0, 0, .3885 - R - .0095))


def build():
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); NU, NV = 56, 28
    def at(i, j): lon, lat = math.radians(-180 + 360 * i / NU - FACING), math.radians(-90 + 180 * j / NV); return Vector((R * math.sin(lon) * math.cos(lat), -R * math.cos(lon) * math.cos(lat), R * math.sin(lat)))
    grid = {(i, j): bm.verts.new(at(i, j)) for j in range(1, NV) for i in range(NU)}; s, n = bm.verts.new((0, 0, -R)), bm.verts.new((0, 0, R))
    for i in range(NU):
        for j in range(NV):
            c = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            if j == 0: c = [(i + .5, 0), (i + 1, 1), (i, 1)]
            if j == NV - 1: c = [(i, j), (i + 1, j), (i + .5, NV)]
            f = bm.faces.new([s if q == 0 else n if q == NV else grid[p % NU, q] for p, q in c])
            for l, (p, q) in zip(f.loops, c): l[uv].uv = (p / NU, q / NV)
    tilt = Matrix.Rotation(TURN, 4, "Z") @ Matrix.Rotation(TILT, 4, "Y"); bm.transform(tilt); me = bpy.data.meshes.new("globe-ball"); bm.to_mesh(me); bm.free(); ball = add("globe-ball", me, "globe-map-dark", role="dynamic"); smooth(ball, 180); ball.location = C
    parts = []; steps = 34; bm = bmesh.new(); rings = []               # meridian arm: a flat strip with rounded edges, pole to pole on the right side
    for k in range(steps + 1):
        a = math.pi * k / steps + math.radians(-3) * (1 - 2 * k / steps); out = Vector((math.sin(a), 0, math.cos(a)))
        rings.append([bm.verts.new(out * (R + .0052 + dr) + Vector((0, dy, 0))) for dr, dy in ((0, -.0040), (.0008, -.0048), (.0022, -.0048), (.0030, -.0040), (.0030, .0040), (.0022, .0048), (.0008, .0048), (0, .0040))])
    for a, b in zip(rings, rings[1:]):
        for i in range(8): bm.faces.new((a[i], a[i - 1], b[i - 1], b[i]))
    bm.faces.new(rings[0]); bm.faces.new(rings[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.transform(Matrix.Translation(C) @ tilt); me = bpy.data.meshes.new("arm"); bm.to_mesh(me); bm.free(); arm = add("arm", me, "metal-aluminum-satin", role="dynamic"); smooth(arm, 60); parts.append(arm)
    for s in (-1, 1):                                                  # the two pins
        pin = lathe("pin", [(0, R - .0015), (.0022, R - .0015), (.0022, R + .0070), (.0042, R + .0074), (.0046, R + .0092), (.0034, R + .0112), (0, R + .0118)], "metal-chrome-polished", 20, role="dynamic"); pin.data.transform(Matrix.Translation(C) @ tilt @ (Matrix.Identity(4) if s > 0 else Matrix.Rotation(math.pi, 4, "X"))); parts.append(pin)
    top = C.z - R - .0070
    parts.append(lathe("stem", [(.0220, .0262), (.0212, .0285), (.0175, .0330), (.0140, .0400), (.0118, .0520), (.0112, top - .020), (.0122, top - .012), (.0150, top - .005), (.0156, top + .0005), (.0080, top + .0030), (0, top + .0034)], "metal-aluminum-satin", 32, role="dynamic"))
    parts.append(lathe("plate", [(0, 0), (.0625, 0), (.0640, .0012), (.0640, .0050), (.0625, .0062), (0, .0062)], "metal-aluminum-satin", 48, role="dynamic"))
    puck = lathe("globe-foot", [(0, .0064), (.0650, .0064), (.0672, .0082), (.0672, .0242), (.0650, .0262), (0, .0262)], "glass-clear", 48, role="glass"); smooth(puck, 40)
    join("globe-stand", parts)
