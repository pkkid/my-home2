"""Two stacked white boxes, each with two bamboo drawer fronts and a small notch to pull them by."""
from famkit import *


def build():
    w, d, H = 0.31, 0.314, 0.1445; t = 0.0085; y = -0.16 + 0.006; white, wood = [], []
    for k in (0, 1):
        z = k * (H + 0.001); wd = lambda lo, hi: white.append(world(box("b", lo, hi, "paint-furniture-white", bevel=0.0010, role="dynamic")))
        wd((-w / 2, y, z), (w / 2, y + d, z + t)); wd((-w / 2, y, z + H - t), (w / 2, y + d, z + H))
        for s in (-1, 1): a, b = sorted((s * w / 2, s * (w / 2 - t))); wd((a, y + 0.0002, z + t), (b, y + d, z + H - t))
        wd((-w / 2 + t, y + 0.0004, z + H / 2 - 0.0025), (w / 2 - t, y + d - 0.01, z + H / 2 + 0.0025)); wd((-w / 2 + t, y + 0.020, z + t), (w / 2 - t, y + 0.022, z + H - t))
        for i in (0, 1):
            z0 = z + (t if i == 0 else H / 2 + 0.0025) + 0.0010; z1 = z0 + H / 2 - t - 0.0025 - 0.0020; hw = w / 2 - t - 0.0010; n = 0.0085; m = 0.0095
            sec = [(-hw, z0), (hw, z0), (hw, z1), (n, z1), (0.0012, z1 - m), (-0.0012, z1 - m), (-n, z1), (-hw, z1)]; bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); y0 = y + 0.0010; e = 0.0008
            def inset(p, q): x, zz = p; return (x - math.copysign(q, x) * (abs(x) > n + 0.001), zz + q * (1 if zz < z0 + 0.001 else -1 if zz > z1 - 0.001 else 0))
            F = [bm.verts.new((inset(p, e)[0], y0, inset(p, e)[1])) for p in sec]; M = [bm.verts.new((p[0], y0 + e, p[1])) for p in sec]; K = [bm.verts.new((p[0], y0 + 0.012, p[1])) for p in sec]
            f = [bm.faces.new((F[0], F[1], F[4], F[5])), bm.faces.new((F[1], F[2], F[3], F[4])), bm.faces.new((F[0], F[5], F[6], F[7]))]
            for A, B2 in ((F, M), (M, K)):
                for j in range(8): q = (j + 1) % 8; bm.faces.new((A[j], B2[j], B2[q], A[q]))
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new("front"); bm.to_mesh(me); bm.free(); o = add("front", me, "wood-maple", role="dynamic"); harden(o, 30); grain(o, "x", 3 * k + i + 2); wood.append(o)
    center([fuse("boxes", white), fuse("fronts", wood)])


def world(o): world_uv(o); return o
