"""Cloth desk mat with our own picture of a sea serpent and a ship, and a stitched black edge."""
from kidkit import *


def build():
    W, D = 0.40, 0.15; me = bpy.data.meshes.new("mat"); P = outline(W - 0.001, D - 0.001, 0.014, 6); n = len(P); bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); L = [[bm.verts.new((x * (1 - e / W), y * (1 - e / D), z)) for x, y in P] for z, e in ((0.0, 0.0008), (0.0006, 0.0), (0.0026, 0.0), (0.0032, 0.0008))]
    for a, b in zip(L, L[1:]):
        for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bm.faces.new(L[-1]); bm.faces.new(L[0][::-1])
    for f in bm.faces:
        for l in f.loops: l[uv].uv = (0.5 + l.vert.co.x / 0.8, 0.5 + l.vert.co.y / 0.30)
    bm.to_mesh(me); bm.free(); o = add("mat", me, "print-sea-serpent", role="shell"); smooth(o, 40); e = rod("edge", [(x * (W - 0.0012) / (W - 0.001), y, 0.0019) for x, y in P], 0.0018, "rubber-black", 6, closed=True, role="shell"); fuse("mat", [o, e])
