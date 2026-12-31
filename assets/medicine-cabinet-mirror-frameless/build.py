"""Mirror cabinet set into the wall: one frameless mirror door with a wide polished bevel, a thin white door behind it. Wall at y=0.015, z=0 is the lower edge."""
from bl.common import *
from bathkit import *

W, T, HH, B = 0.435, 0.030, 0.535, 0.0165; F = -T / 2                               # B: width of the bevel


def build():
    door = box("door", (-W / 2 + 0.004, F + 0.0062, 0.004), (W / 2 - 0.004, T / 2, HH - 0.004), "paint-cabinet-white", bevel=0.001)
    pts = lambda i, y: [(s * (W / 2 - i), y, z) for s, z in ((-1, i), (1, i), (1, HH - i), (-1, HH - i))]; me = bpy.data.meshes.new("m"); me.from_pydata(pts(B, F), [], [(0, 1, 2, 3)]); add("mirror", me, "mirror-silver", role="mirror")
    a, b, c, d = pts(B, F), pts(0.0004, F + 0.0026), pts(0, F + 0.0030), pts(0, F + 0.0062); v = a + b + c + d + pts(0.01, F + 0.0062); f = [(q * 4 + k, q * 4 + 4 + k, q * 4 + 4 + (k + 1) % 4, q * 4 + (k + 1) % 4) for q in range(4) for k in range(4)]; me = bpy.data.meshes.new("b"); me.from_pydata(v, [], f); o = add("bevel", me, "metal-mirror-bevel", role="dynamic")
    if sum(p.normal.y for p in list(o.data.polygons)[:4]) > 0: o.data.flip_normals()
    world_uv(o); hinge = [box("hinge", (W / 2 - 0.030, F + 0.0055, z - 0.016), (W / 2 - 0.0045, T / 2 - 0.001, z + 0.016), "metal-nickel", bevel=0.001) for z in (0.07, HH - 0.07)]; fuse("hinges", hinge, "dynamic")
