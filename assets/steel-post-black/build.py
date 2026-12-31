"""The round steel post under the beam: cap plate, base plate with bolts, and striped yellow and black padding on its lower part."""
from garagekit import *


def build():
    M = "enamel-black-cabinet"; r = 0.0445; o = [pipe([(0, 0, 0.008), (0, 0, 2.292)], r, M, bend=0, segments=40, caps=False), plate(rrect(-0.075, -0.075, 0.075, 0.075, 0.004, 3), 0.009, M, 0.0012, "xy", 0), plate(rrect(-0.075, -0.060, 0.075, 0.060, 0.004, 3), 0.009, M, 0.0012, "xy", 2.291), turned([(r + 0.005, 0), (r + 0.0015, 0.004), (r, 0.006)], (0, 0, 0.0085), (0, 0, 1), M, 40), turned([(r + 0.005, 0), (r + 0.0015, 0.004), (r, 0.006)], (0, 0, 2.2915), (0, 0, -1), M, 40)]
    for x in (-0.058, 0.058):
        for y in (-0.058, 0.058): o += hexbolt((x, y, 0.009), (0, 0, 1), 0.0075, 0.007, "steel-galvanized")
        o += hexbolt((x, -0.045, 2.291), (0, 0, -1), 0.0065, 0.005, "steel-galvanized") + hexbolt((x, 0.045, 2.291), (0, 0, -1), 0.0065, 0.005, "steel-galvanized")
    fuse("post", o, "shell"); from mathutils import noise
    z0, z1, R, n = 0.030, 1.120, 0.0645, 48; prof = [(R - 0.019, z0 + 0.002), (R - 0.010, z0), (R - 0.004, z0 + 0.0015), (R - 0.001, z0 + 0.006), (R, z0 + 0.014)] + [(R, z0 + 0.014 + (z1 - z0 - 0.028) * k / 30) for k in range(1, 31)] + [(R - 0.001, z1 - 0.006), (R - 0.004, z1 - 0.0015), (R - 0.010, z1), (R - 0.019, z1 - 0.002)]
    bm = bmesh.new(); lay = bm.loops.layers.uv.new("UVMap"); rows = []
    for q, z in prof:                                      # wraps around once and closes with a seam at the back
        row = []
        for i in range(n + 1):
            a = math.pi / 2 + 2 * math.pi * i / n; e = min(i, n - i) / n; k = q - 0.0028 * math.exp(-(e / 0.012) ** 2) + 0.0010 * noise.noise(V((math.cos(a) * 1.5, math.sin(a) * 1.5, z * 5))); a += (0.004 if i == 0 else -0.004 if i == n else 0); row.append(bm.verts.new((k * math.cos(a), k * math.sin(a), z)))
        rows.append(row)
    run = [0]
    for a, b in zip(prof, prof[1:]): run.append(run[-1] + math.dist(a, b))
    for k in range(len(rows) - 1):
        for i in range(n):
            f = bm.faces.new((rows[k][i], rows[k][i + 1], rows[k + 1][i + 1], rows[k + 1][i]))
            for l, (u, v) in zip(f.loops, ((i, k), (i + 1, k), (i + 1, k + 1), (i, k + 1))): l[lay].uv = (u / n, run[v] / 0.40)
    bm.normal_update()
    if sum(f.normal.dot(V((f.calc_center_median().x, f.calc_center_median().y, 0))) for f in bm.faces) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new("padding"); bm.to_mesh(me); bm.free(); smooth(add("padding", me, "foam-hazard-stripe"), 70)
