"""Curtain rod of dark pewter: two tubes, one sliding inside the other, three wall brackets, and trumpet ends with ribs and a round button.
Origin: middle of the underside, like the layout counts it. The wall is behind it, toward +y."""
import math
from mathutils import Matrix
from bl.common import *
DARK, R, L, Z, BACK = "metal-pewter-dark", .0110, 1.95, .025, .0795   # the wall is 80 mm behind the middle of the rod


def along(o, x, flip=False):
    """A part turned around +Z becomes one around +X, starting at x."""
    o.data.transform(Matrix.Translation((x, 0, Z)) @ Matrix.Rotation(math.radians(-90 if flip else 90), 4, "Y")); return o


def build():
    P = []; e = L / 2 - .070
    P.append(along(lathe("tube", [(R, 0), (R, e - .02), (R, e)], DARK, 28), .0)); P.append(along(lathe("tube", [(R - .0016, 0), (R - .0016, e)], DARK, 28), .0, True))
    P.append(along(lathe("collar", [(R - .0016, -.004), (R + .0006, -.0035), (R + .0012, -.002), (R + .0012, .004), (R, .005)], DARK, 28), .0))
    prof = [(R - .002, -.004), (R + .0030, -.0035), (R + .0036, -.0015), (R + .0030, .001), (R + .0004, .003), (R - .0002, .0075), (R + .0028, .0095), (R + .0036, .0125), (R + .0028, .0150), (R - .0005, .0170), (R - .0010, .0220), (R + .0010, .0300), (R + .0050, .0370), (R + .0105, .0415),
            (.0236, .0440), (.0248, .0465), (.0244, .0490), (.0226, .0505), (.0232, .0525), (.0250, .0550), (.0246, .0585), (.0225, .0605), (.0180, .0612), (.0172, .0625), (.0166, .0650), (.0130, .0680), (.0070, .0696), (0, .0700)]
    for s in (1, -1):
        o = lathe("end", prof, DARK, 40); smooth(o, 32); P.append(along(o, s * e, s < 0))
    for x in (-.888, 0, .888):                                      # plate on the wall, a slim arm, and a cup under the rod
        P.append(box("plate", (x - .0095, BACK - .0035, Z - .012), (x + .0095, BACK, Z + .044), DARK, .0015))
        P.append(tube("arm", [Vector(q) for q in [(x, BACK - .003, Z + .012), (x, BACK - .020, Z + .010), (x, .030, Z - .010), (x, .013, Z - .0185), (x, .001, Z - R - .0035)]], [.0042] * 5, DARK, 10))
        a = [math.radians(q) for q in range(-160, 21, 15)]; bm = bmesh.new(); rows = []
        for r, w in ((R + .0003, .0062), (R + .0026, .0062), (R + .0026, -.0062), (R + .0003, -.0062)): rows.append([bm.verts.new((x + w, r * math.cos(q), Z + r * math.sin(q))) for q in a])
        for p, q in zip(rows, rows[1:] + rows[:1]):
            for i in range(len(a) - 1): bm.faces.new((p[i], p[i + 1], q[i + 1], q[i]))
        for i in (0, -1): bm.faces.new([w[i] for w in rows])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new("cup"); bm.to_mesh(me); bm.free(); o = add("cup", me, DARK); smooth(o, 40); P.append(o)
        for z in (-.004, .036): s = lathe("screw", [(.0034, 0), (.0034, .0006), (.0024, .0016), (0, .0020)], DARK, 12); s.data.transform(Matrix.Translation((x, BACK - .0034, Z + z)) @ Matrix.Rotation(math.radians(90), 4, "X")); P.append(s)
    for o in P: world_uv(o)
    join("rod", P)
