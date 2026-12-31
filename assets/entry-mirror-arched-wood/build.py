"""Mirror with a round arch in a thin frame of warm brown wood. Origin: the wall, middle of the lower edge."""
from shapes import *


def build():
    W, H, t = 0.290, 0.860, 0.020; path = [(-W, 0), (-W, H - W)] + [(-W * math.cos(a), H - W + W * math.sin(a)) for a in (math.pi * k / 32 for k in range(1, 32))] + [(W, H - W), (W, 0)]
    def off(d): return [(-W + d, d), (-W + d, H - W)] + [(-(W - d) * math.cos(a), H - W + (W - d) * math.sin(a)) for a in (math.pi * k / 32 for k in range(1, 32))] + [(W - d, H - W), (W - d, d)]
    prof = [(0, 0), (0, 0.024), (0.002, 0.026), (t - 0.004, 0.026), (t, 0.022), (t, 0.006)]; rings = [[(x, -y, z) for x, z in off(d)] for d, y in prof]; f = loft("frame", [list(r) for r in rings], "wood-walnut-warm", caps=False, angle=30); bmx = bmesh.new(); bmx.from_mesh(f.data); bmesh.ops.recalc_face_normals(bmx, faces=bmx.faces[:]); n = sum(q.normal.y * q.calc_area() for q in bmx.faces)
    if n > 0: bmesh.ops.reverse_faces(bmx, faces=bmx.faces[:])
    bmx.to_mesh(f.data); bmx.free(); g = off(t - 0.001); pane("mirror", [(x, -0.012, z) for x, z in g][::-1], "mirror-silver", "mirror"); b = extrude("back", off(0.004), 0.005, "cardboard-gray", at=-0.0055); world_uv(b); m = bpy.data.objects["mirror"]
    if m.data.polygons[0].normal.y > 0: m.data.flip_normals()
