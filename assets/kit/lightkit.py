"""Parts the two bedside lamps and the fan of the primary bedroom share: thin cloth and glass, bulbs, sockets, harps, and four-sided shades."""
import math
import numpy as np
from bl.common import *
from lampkit import (band, bulb, curve, fuse, harp, outline, place, prism, rod, shell, socket, spider, square_shade, turned)


def hoop(name, points, radius, mat, segments=6, role="dynamic"):
    """A closed round cord that lies level, like the wire in the rim of a shade. points: once around, the first one not repeated."""
    P = [Vector(p) for p in points]; m = len(P); bm = bmesh.new(); L = []
    for i, p in enumerate(P):
        t = (P[(i + 1) % m] - P[i - 1]); t.z = 0; t.normalize(); n = Vector((t.y, -t.x, 0)); L.append([bm.verts.new(p + (n * math.cos(a) + Vector((0, 0, 1)) * math.sin(a)) * radius) for a in (2 * math.pi * (k + .5) / segments for k in range(segments))])
    for i in range(m):
        a, b = L[i], L[(i + 1) % m]
        for k in range(segments): bm.faces.new((a[k], b[k], b[(k + 1) % segments], a[(k + 1) % segments]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, mat, role=role); smooth(o, 65); world_uv(o); return o
