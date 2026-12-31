"""Digital game clock: a wedge-shaped body, a sunken display on the sloping front, five small buttons, and a seesaw rocker with orange-red ends."""
import math
from bl.common import *

W, B = 0.18, "plastic-black-matte"
FOOT, KNEE, TOPF, TOPB = (-0.045, 0.0015), (-0.045, 0.011), (-0.0135, 0.0445), (0.018, 0.0445)      # outline from the side: y, z
LEAN = math.atan2(TOPF[1] - KNEE[1], TOPF[0] - KNEE[0])


def front(o, up):
    """Puts a part modeled flat (x right, y up the slope, z out of the face) onto the sloping front, `up` meters above its middle."""
    m = Vector((0, (KNEE[0] + TOPF[0]) / 2, (KNEE[1] + TOPF[1]) / 2)); v = Vector((0, math.cos(LEAN), math.sin(LEAN))); n = Vector((0, -math.sin(LEAN), math.cos(LEAN)))
    M = Matrix((Vector((1, 0, 0)), v, n)).transposed().to_4x4(); M.translation = m + v * up; o.data.transform(M); return o


def build():
    out = [FOOT, KNEE, TOPF, TOPB, (0.045, 0.014), (0.045, 0.0015)]; bm = bmesh.new(); f = bm.faces.new([bm.verts.new((-W / 2, y, z)) for y, z in out])
    e = bmesh.ops.extrude_face_region(bm, geom=[f]); bmesh.ops.translate(bm, verts=[v for v in e["geom"] if isinstance(v, bmesh.types.BMVert)], vec=(W, 0, 0)); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.0035, segments=3, profile=0.5, affect="EDGES"); me = bpy.data.meshes.new("body"); bm.to_mesh(me); bm.free(); body = add("body", me, B, role="dynamic"); harden(body, 40)
    parts = [body]
    ring = box("bezel", (-0.063, -0.0155, -0.002), (0.063, 0.0155, 0.0016), "lacquer-black-gloss", bevel=0.0011, role="dynamic"); cut(ring, (-0.0562, -0.0124, 0.0003), (0.0562, 0.0124, 0.01)); harden(ring, 40); parts.append(front(ring, 0.0052))
    for k in range(5): parts.append(front(box("button", (-0.052 + k * 0.026 - 0.0052, -0.0022, -0.001), (-0.052 + k * 0.026 + 0.0052, 0.0022, 0.0014), "rubber-black", bevel=0.0010, role="dynamic"), -0.0168))
    parts += [box("foot", (x - 0.007, y - 0.005, 0), (x + 0.007, y + 0.005, 0.0025), "rubber-black", bevel=0.0008, role="dynamic") for x in (-0.075, 0.075) for y in (-0.032, 0.032)]
    parts.append(box("saddle", (-0.012, -0.010, 0.0435), (0.012, 0.0145, 0.0482), B, bevel=0.0012, role="dynamic"))
    o = join("clock", parts); world_uv(o)
    screen = bpy.data.meshes.new("display"); screen.from_pydata([(-0.056, -0.01225, 0), (0.056, -0.01225, 0), (0.056, 0.01225, 0), (-0.056, 0.01225, 0)], [], [(0, 1, 2, 3)]); uv = screen.uv_layers.new(name="UVMap")
    for l, c in zip(uv.data, ((0, 0), (1, 0), (1, 1), (0, 1))): l.uv = c
    front(add("display", screen, "screen-lcd-gray", role="dynamic"), 0.0052).data.transform(Matrix.Translation(Vector((0, -math.sin(LEAN), math.cos(LEAN))) * 0.0006))
    # rocker: a shallow V seen from the front, tipped to one side
    n, half, bm = 10, 0.082, bmesh.new(); rows = []
    for i in range(2 * n + 1):
        x = (i / n - 1) * half; a = abs(x) / half; top = 0.0535 + 0.0040 * a; low = 0.0492 + 0.0012 * a; end = max(0.0, a - 0.94) / 0.06; hy = 0.0108 - 0.0016 * end; b = 0.0016
        rows.append([bm.verts.new((x, 0.0022 + y, z - 0.0009 * end * (z > low + 0.001))) for y, z in ((-hy, low), (-hy, top - b), (-hy + b * 0.35, top - b * 0.35), (-hy + b, top), (hy - b, top), (hy - b * 0.35, top - b * 0.35), (hy, top - b), (hy, low))])
    for a, b in zip(rows, rows[1:]):
        for i in range(8):
            q = bm.faces.new((a[i], a[(i + 1) % 8], b[(i + 1) % 8], b[i])); q.material_index = 1 if abs(q.calc_center_median().x) > 0.048 else 0
    for r in (rows[0], rows[-1]): bm.faces.new(r).material_index = 1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new("rocker"); bm.to_mesh(me); bm.free(); r = add("rocker", me, [B, "plastic-orange-red"], role="dynamic"); harden(r, 38); world_uv(r)
    c = Vector((0, 0.0022, 0.0485)); r.data.transform(Matrix.Translation(-c)); r.data.transform(Matrix.Rotation(math.radians(1.6), 4, "Y")); r.location = c
