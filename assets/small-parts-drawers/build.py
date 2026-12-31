"""Four black cabinets, two by two: three rows of three drawers on top, six rows of five small ones and three rows of three below."""
from famkit import *


SM = "plastic-drawer-smoke"


def build():
    W, D = 0.61, 0.30; K = "plastic-black-satin"; body, fr = [], []; y = -D / 2; cw = W / 2 - 0.0005; b = lambda lo, hi, e: body.append(box("b", lo, hi, K, bevel=e, role="shell"))
    for c in (0, 1):
        x0 = -W / 2 + c * (cw + 0.001); x1 = x0 + cw
        for z0, z1, rows in ((0.0, 0.422, [3, 3, 3, 5, 5, 5, 5, 5, 5]), (0.4225, 0.64, [3, 3, 3])):
            t = 0.0065; b((x0, y, z1 - 0.016), (x1, -y, z1), 0.0022); b((x0, y, z0), (x1, -y, z0 + 0.011), 0.0022)
            for a, e in ((x0, x0 + t), (x1 - t, x1)): b((a, y + 0.0003, z0 + 0.008), (e, -y - 0.0003, z1 - 0.010), 0.0016)
            b((x0 + t - 0.001, y + 0.0300, z0 + 0.008), (x1 - t + 0.001, y + 0.0312, z1 - 0.010), 0)
            hs = [0.0590 if n == 3 else 0.0337 for n in rows]; k = (z1 - z0 - 0.027) / sum(hs); z = z0 + 0.011
            for r, (n, h) in enumerate(zip(rows, hs)):
                h *= k; w = (cw - 2 * t) / n
                if r: b((x0 + t - 0.001, y + 0.0020, z - 0.0009), (x1 - t + 0.001, y + 0.030, z + 0.0009), 0.0004)
                for i in range(n): fr.append(front(x0 + t + i * w + 0.0009, x0 + t + (i + 1) * w - 0.0009, z + 0.0016, z + h - 0.0022, y + 0.0045, (r * 7 + i * 3 + c * 11 + n)))
                z += h
    o = fuse("frames", body); f = join("drawers", fr); f["role"] = "shell"


def front(x0, x1, z0, z1, y, seed):
    """One drawer front: a panel, a lip along the top that one pulls, and a low rib at the bottom, as one folded skin."""
    s = 0.0004 * ((seed % 5) - 2); y += s; sec = [(y + 0.012, z0), (y + 0.0006, z0), (y, z0 + 0.0010), (y, z1 - 0.0062), (y - 0.0072, z1 - 0.0036), (y - 0.0078, z1 - 0.0022), (y - 0.0066, z1 - 0.0012), (y + 0.002, z1), (y + 0.012, z1)]; bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); L = [[bm.verts.new((x, a, z)) for a, z in sec] for x in (x0, x1)]; S = 0.4; du, dv = (seed * 0.137) % 1, (seed * 0.311) % 1
    fs = [bm.faces.new((L[0][k], L[1][k], L[1][k + 1], L[0][k + 1])) for k in range(len(sec) - 1)] + [bm.faces.new(L[0][::-1][1:-1] if False else L[0][1:-1][::-1]), bm.faces.new(L[1][1:-1])]
    for f in fs:
        f.normal_update()
        for l in f.loops: c = l.vert.co; l[uv].uv = ((c.x if abs(f.normal.x) < 0.7 else c.y) / S + du, (c.z if abs(f.normal.z) < 0.7 else c.y) / S + dv)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new("front"); bm.to_mesh(me); bm.free(); o = add("front", me, SM, role="shell"); smooth(o, 25); return o
