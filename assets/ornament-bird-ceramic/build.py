"""Small plump ceramic bird, glazed off-white, with blue-gray wings, a short beak, and a raised tail."""
import math
from bl.common import *


def egg(at, radii, tilt=0.0, turn=0.0, mat=None, seg=24, rings=14, point=0.0):
    """An ellipsoid; `point` draws its +X end out to a tip."""
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=1)
    for v in bm.verts:
        x, y, z = v.co.z, v.co.y, v.co.x; k = 1 - point * max(0, x) ** 1.3; v.co = Vector((x * radii[0], y * radii[1] * k, z * radii[2] * k))
    bm.transform(Matrix.Translation(at) @ Matrix.Rotation(turn, 4, "Z") @ Matrix.Rotation(-tilt, 4, "Y")); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new("egg"); bm.to_mesh(me); bm.free(); o = add("egg", me, mat, role="dynamic"); smooth(o, 180); return o


def build():
    body = join("body", [egg((0.003, 0, 0.0235), (0.0265, 0.0205, 0.0215), 0.30), egg((-0.008, 0, 0.0350), (0.0165, 0.0165, 0.0200), -0.5), egg((-0.0145, 0, 0.0515), (0.0142, 0.0132, 0.0134)), egg((0.0245, 0, 0.0325), (0.0145, 0.0078, 0.0042), 0.62, point=0.1)])
    for kind, values in (("REMESH", {"mode": "VOXEL", "voxel_size": 0.0011}), ("SMOOTH", {"iterations": 14, "factor": 0.5}), ("DECIMATE", {"ratio": 1.0})):
        m = body.modifiers.new(kind, kind)
        for k, v in values.items(): setattr(m, k, v)
        if kind == "DECIMATE": bpy.context.view_layer.update(); n = len(body.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.polygons) * 2; m.ratio = 1080 / n
    apply(body); body.data.materials.clear(); body.data.materials.append(material("ceramic-white")); low = min(v.co.z for v in body.data.vertices)
    for v in body.data.vertices: v.co.z = max(v.co.z, low + 0.0016)                      # flat underside to stand on
    smooth(body, 180); parts = [body, egg((-0.0280, 0, 0.0508), (0.0052, 0.0030, 0.0027), -0.12, math.pi, "glaze-blue-gray", 10, 6, 0.9)]
    for s in (-1, 1):
        parts.append(egg((0.0065, s * 0.0172, 0.0300), (0.0195, 0.0046, 0.0112), 0.28, -s * 0.24, "glaze-blue-gray", 16, 8, 0.55))
        parts.append(egg((-0.0215, s * 0.0100, 0.0545), (0.0013, 0.0013, 0.0013), mat="lacquer-black-gloss", seg=8, rings=5))
    o = join("bird", parts); world_uv(o); lo = [min(v.co[i] for v in o.data.vertices) for i in range(3)]; hi = [max(v.co[i] for v in o.data.vertices) for i in range(3)]; k = min(0.07 / (hi[2] - lo[2]), 0.076 / (hi[0] - lo[0]))
    o.data.transform(Matrix.Scale(k, 4) @ Matrix.Translation((-(lo[0] + hi[0]) / 2, 0, -lo[2])))
