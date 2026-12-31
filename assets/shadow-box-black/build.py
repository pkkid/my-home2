"""Open black shadow box: four thin boards, mitered at the corners, and a back panel. The wall is behind it."""
from bl.common import *


def shadow_box(w, h, depth=0.11, wall=0.009, mat="wood-ebony"):
    bm = bmesh.new(); y0, y1 = -depth / 2, depth / 2; b = 0.0012
    ring = lambda i, y: [bm.verts.new(p) for p in ((-w / 2 + i, y, i), (w / 2 - i, y, i), (w / 2 - i, y, h - i), (-w / 2 + i, y, h - i))]
    rows = [ring(0.0006, y1), ring(0, y1 - 0.0006), ring(0, y0 + b), ring(b, y0), ring(wall - b, y0), ring(wall, y0 + b), ring(wall, y1 - 0.006)]
    for p, q in zip(rows, rows[1:]):
        for k in range(4): bm.faces.new((p[k], p[(k + 1) % 4], q[(k + 1) % 4], q[k]))
    bm.faces.new(rows[-1]); bm.faces.new(rows[0][::-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new("shadow-box"); bm.to_mesh(me); bm.free(); o = add("shadow-box", me, mat); harden(o, 20)
    spec = material_spec(mat).get("size_m", [1, 1]); uv = me.uv_layers.new(name="UVMap")
    for p in me.polygons:                                   # grain along every board
        flat = abs(p.normal.y) > 0.8; level = abs(p.normal.z) > 0.5 or (flat and abs(p.center.z - h / 2) * w > abs(p.center.x) * h)
        for i in p.loop_indices:
            c = me.vertices[me.loops[i].vertex_index].co; a, b2 = (c.x, c.y + c.z) if level else (c.z, c.y + c.x); uv.data[i].uv = (a / spec[0], b2 / spec[1])
    return o


def build():
    shadow_box(0.23, 0.22)
