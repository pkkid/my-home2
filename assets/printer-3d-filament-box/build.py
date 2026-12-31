"""A filament box: a dark tub with four feed slots at the front, four spools on rollers side by side, and a clear half-round lid with a round vent at each end."""
from bl.common import *
from spool import *


def build():
    M, D, S = "plastic-smoke-dark", "plastic-black-matte", "plastic-graphite"; parts = []; ZT = 0.112
    # ---- tub: wider at the top, a rim around it
    def ring(w, d, r, z): return [(x, y, z) for x, y in rounded([(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)], r, 5)]
    tub = loft("tub", [ring(0.332, 0.238, 0.020, 0.0), ring(0.336, 0.242, 0.022, 0.003), ring(0.340, 0.247, 0.022, 0.020), ring(0.356, 0.265, 0.022, 0.092), ring(0.358, 0.267, 0.022, 0.0935), ring(0.3685, 0.2785, 0.026, 0.0945), ring(0.370, 0.280, 0.027, 0.097), ring(0.370, 0.280, 0.027, ZT - 0.002), ring(0.367, 0.277, 0.026, ZT), ring(0.350, 0.260, 0.020, ZT), ring(0.346, 0.256, 0.018, ZT - 0.004), ring(0.322, 0.228, 0.014, 0.012), ring(0.300, 0.206, 0.010, 0.008)], M, angle=32); world_uv(tub); parts.append(tub)
    for i in range(4):                                      # feed slots, wide at the top, on the sloped front
        x = (i - 1.5) * 0.068; q = [(-0.0060, 0.0), (0.0060, 0.0), (0.0080, 0.040), (-0.0040, 0.040)]; o = slab("slot", rounded(q, 0.0018, 2), 0, 0.0022, "plastic-silver-gray", edge=0.0006, steps=1); o.data.transform(Matrix.Translation((x, -0.1278, 0.034)) @ Matrix.Rotation(math.radians(90 + 7.1), 4, "X")); parts.append(o)
        o = slab("dark", rounded([(-0.003, 0.004), (0.003, 0.004), (0.004, 0.020), (-0.002, 0.020)], 0.001, 2), 0, 0.0024, D, edge=0.0003, steps=1); o.data.transform(Matrix.Translation((x, -0.1278, 0.034)) @ Matrix.Rotation(math.radians(90 + 7.1), 4, "X")); parts.append(o)
    parts.append(place(lathe("button", [(0.0100, 0), (0.0100, 0.0010), (0.0088, 0.0016), (0, 0.0016)], "metal-aluminum-satin", segments=20), (-0.045, -0.1335, ZT - 0.0002)))
    # ---- four spools on rubber rollers, over a black drying tray
    parts.append(box("tray", (-0.155, -0.108, 0.030), (0.155, 0.108, 0.034), D, bevel=0.001))
    for y in (-0.052, 0.052): parts.append(rod("roller", [(-0.158, y, 0.0385), (0.158, y, 0.0385)], 0.0075, "rubber-black", segments=12))
    R, zc = 0.087, 0.1125
    for i, f in enumerate(("filament-charcoal", "filament-red-smoked", "filament-charcoal", "filament-gray")):
        o = fuse("s", spool(f, R=R, W=0.060, full=(0.86, 0.80, 0.88, 0.72)[i], seg=36)); o.data.transform(Matrix.Translation(((i - 1.5) * 0.0705 - 0.030, 0, zc)) @ Matrix.Rotation(math.radians(90), 4, "Y") @ Matrix.Rotation(0.4 * i, 4, "Z")); parts.append(o)
    for i in range(5): x = (i - 2) * 0.0705; parts.append(slab("wall", rounded([(-0.095, 0.0), (0.095, 0.0), (0.095, 0.040), (0.060, 0.052), (-0.060, 0.052), (-0.095, 0.040)], 0.006, 2), 0, 0.0016, S, edge=0.0004, steps=1)); parts[-1].data.transform(Matrix.Translation((x + 0.0008, 0, 0.034)) @ Matrix.Rotation(math.radians(90), 4, "Z") @ Matrix.Rotation(math.radians(90), 4, "X") @ Matrix.Translation((0, 0, 0)))
    # ---- lid: a clear half cylinder with rounded ends, a dark hem, a hinge at the back
    A, B, XL, n = 0.124, 0.1185, 0.160, 22; z0 = ZT + 0.003; prof = [(math.cos(a), math.sin(a)) for a in (math.pi * k / n for k in range(n + 1))]; rows = []
    for x, k in ((-XL, 0.0), (-XL, 0.90), (-XL + 0.002, 0.945), (-XL + 0.007, 0.98), (-XL + 0.014, 1.0), (XL - 0.014, 1.0), (XL - 0.007, 0.98), (XL - 0.002, 0.945), (XL, 0.90), (XL, 0.0)): rows.append([(x, c * A * k, z0 + s * B * k) for c, s in prof])
    bm = bmesh.new(); V = [[bm.verts.new(p) for p in r] for r in rows]
    for a, b in zip(V, V[1:]):
        for k in range(n): bm.faces.new((a[k], a[k + 1], b[k + 1], b[k]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if sum(f.normal.z * f.calc_area() for f in bm.faces) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new("lid"); bm.to_mesh(me); bm.free(); lid = add("lid", me, "plastic-clear-gray", role="glass"); smooth(lid, 60); world_uv(lid)
    for s in (-1, 1):
        parts.append(box("hem", (-XL - 0.004, s * (A + 0.004), ZT - 0.0005), (XL + 0.004, s * (A - 0.004), z0 + 0.003), M, bevel=0.0014)); parts.append(box("hem", (s * (XL + 0.004), -A + 0.003, ZT - 0.0005), (s * (XL - 0.003), A - 0.003, z0 + 0.003), M, bevel=0.0014))
        arc = [(s * (XL - 0.0045), c * A * 0.972, z0 + q * B * 0.972) for c, q in prof]; parts.append(rod("rim", arc, 0.0022, M, segments=6))
        for i in range(16): a = 2 * math.pi * i / 16; c = Vector((s * (XL + 0.0002), 0.030 + 0.0185 * math.cos(a), z0 + 0.045 + 0.0185 * math.sin(a))); parts.append(place(lathe("vent", [(0.0024, 0), (0.0024, 0.0006), (0, 0.0006)], "plastic-silver-gray", segments=8), c, (s, 0, 0)))
        parts.append(place(turned("vent", [(0.0260, 0), (0.0260, 0.0007), (0.0245, 0.0007), (0.0245, 0)], "plastic-silver-gray", segments=32), (s * (XL + 0.0001), 0.030, z0 + 0.045), (s, 0, 0)))
    fuse("filament-box", parts)
