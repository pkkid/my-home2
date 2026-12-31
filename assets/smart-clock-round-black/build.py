"""Round bedside clock: a small ball with a flat base and a round face that leans back. The upper part of the face is dark glass with the digits
behind it, its own object "display" (uv 0 to 1 over the rectangle around it); the lower part and the ball are dark knitted cloth."""
import math
import bmesh, bpy
from mathutils import Matrix, Vector
from bl.common import *
R, FACE, TILT, SEG = .0545, .0490, 22, 72                       # ball, face, how far the face leans back
CUT = -.0095                                                    # the glass ends this far below the middle of the face


def build():
    lean = Matrix.Rotation(math.radians(90 - TILT), 4, "X"); d = math.sqrt(R * R - FACE * FACE)          # local +z looks out of the face
    base = -.0480                                               # floor under the middle of the ball
    ang = lambda a: (R * math.sin(a), R * math.cos(a)); a0 = math.asin(FACE / R); prof = [(FACE - .0004, d + .0010), (FACE + .0008, d + .0008), (FACE + .0014, d - .0002)] + [ang(a0 + .035 + (math.pi - a0 - .035) * i / 26) for i in range(27)]
    ball = lathe("ball", prof[::-1], "fabric-speaker-black", SEG, role="dynamic"); me = ball.data
    ball.data.transform(lean); bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, base + .0016), plane_no=(0, 0, -1), clear_outer=True); bm.to_mesh(me); bm.free()
    uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap"); s = material_spec("fabric-speaker-black")["size_m"][0]
    for p in me.polygons:                                       # cloth wrapped from the back: rings around the face axis, no smear
        c = [lean.inverted() @ me.vertices[v].co for v in p.vertices]; m = sum(c, Vector()) / len(c); am = math.atan2(m.y, m.x)
        for l, v in zip(p.loop_indices, c):
            a = math.atan2(v.y, v.x) if math.hypot(v.x, v.y) > 1e-5 else am; a = am + (a - am + math.pi) % (2 * math.pi) - math.pi; t = math.acos(max(-1, min(1, v.z / v.length)))
            uv.data[l].uv = (round(2 * math.pi * R / s) * a / (2 * math.pi), t * R / s)
    smooth(ball, 60)
    # ---- the face, in its own plane: glass above, cloth below
    r = FACE - .0004; q0 = math.asin(CUT / r); up = [(r * math.cos(q0 + (math.pi - 2 * q0) * i / 48), r * math.sin(q0 + (math.pi - 2 * q0) * i / 48)) for i in range(49)]
    low = [(r * math.cos(math.pi - q0 + (math.pi + 2 * q0) * i / 26), r * math.sin(math.pi - q0 + (math.pi + 2 * q0) * i / 26)) for i in range(27)]
    def sheet(name, ring, z, mat, soft):
        c = Vector((sum(x for x, _ in ring) / len(ring), sum(y for _, y in ring) / len(ring), 0)); bm = bmesh.new()
        L = [[bm.verts.new((c.x + (x - c.x) * (1 - k / r), c.y + (y - c.y) * (1 - k / r), zz)) for x, y in ring] for k, zz in soft]; n = len(ring)
        for a, b in zip(L, L[1:]):
            for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
        bm.faces.new(L[-1]); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, mat, role="dynamic"); u = me.uv_layers.new(name="UVMap")
        for l in me.loops: v = me.vertices[l.vertex_index].co; u.data[l.index].uv = ((v.x + r) / (2 * r), (v.y - CUT) / (r - CUT)) if name == "display" else (v.x / s, v.y / s)
        o.data.transform(lean); return o
    z = d + .0010
    glass = sheet("display", up, z, "display-black-glass", [(0, z - .0012), (0, z + .0004), (.0004, z + .0009), (.0012, z + .0011)]); smooth(glass, 30)
    cloth = sheet("cloth", low, z, "fabric-speaker-black", [(0, z - .0014), (.0002, z - .0002), (.0008, z + .0003), (.0020, z + .0005)]); smooth(cloth, 40)
    a = math.asin((-base) / R * .999) if -base < R else 0; rb = math.sqrt(R * R - (base + .0016) ** 2)
    foot = lathe("foot", [(0, base), (rb - .0050, base), (rb - .0032, base + .0006), (rb - .0030, base + .0022)], "rubber-black", 48, role="dynamic")
    body = [ball, cloth, foot]
    for i in range(3):                                          # three flat buttons on the crown, behind the face
        b = lathe("button", [(.0052, -.0004), (.0052, .0005), (.0046, .0009), (0, .0010)], "rubber-black", 18, role="dynamic"); v = Vector((math.sin((i - 1) * .30), .42, 1)).normalized()
        b.data.transform(Matrix.Translation(v * (R - .0002)) @ v.to_track_quat("Z", "Y").to_matrix().to_4x4()); body.append(b)
    join("clock-body", body)
    for o in bpy.data.objects: o.data.transform(Matrix.Translation((0, 0, -base)))
    P = [v.co for o in bpy.data.objects for v in o.data.vertices]; my = (min(p.y for p in P) + max(p.y for p in P)) / 2
    for o in bpy.data.objects: o.data.transform(Matrix.Translation((0, -my, 0)))
