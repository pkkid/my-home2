"""Both metal signs from the garage: a sheet with rounded corners. A rolled rim stands up a little along the edge."""
import math
import bmesh, bpy
from bl.common import *

W, H, R = 0.203, 0.305, 0.0105


def ring(inset, n=7):
    w, h, r = W / 2 - inset, H / 2 - inset, max(0.0015, R - inset); out = []
    for cx, cz, a in ((w - r, h - r, 0), (-w + r, h - r, 90), (-w + r, -h + r, 180), (w - r, -h + r, 270)): out += [(cx + r * math.cos(math.radians(a + 90 * k / n)), cz + r * math.sin(math.radians(a + 90 * k / n))) for k in range(n + 1)]
    return out


def sign(k):
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap")
    #        in from the edge, out from the door
    rows = [[bm.verts.new((x, -y, z)) for x, z in ring(i)] for i, y in ((0.0006, 0.0), (0.0, 0.0008), (0.0002, 0.0020), (0.0010, 0.0027), (0.0022, 0.0029), (0.0034, 0.0026), (0.0046, 0.0018), (0.0062, 0.0014))]; n = len(rows[0])
    for A, B in zip(rows, rows[1:]):
        for i in range(n): bm.faces.new((A[i], A[(i + 1) % n], B[(i + 1) % n], B[i]))
    bm.faces.new(rows[-1])
    for f in bm.faces:
        for l in f.loops: l[uv].uv = (l.vert.co.x / W + 0.5, l.vert.co.z / H + 0.5)
    bm.normal_update()
    if sum(f.normal.y * f.calc_area() for f in bm.faces) > 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new("sign"); bm.to_mesh(me); bm.free(); o = add("sign", me, f"art-garage-poster-{k}", role="dynamic"); harden(o, 50)
    return o
