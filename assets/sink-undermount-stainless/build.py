"""A pressed steel single bowl that hangs under the granite, a few millimeters wider than the cutout, with a steel basket strainer."""
import sys, pathlib, importlib.util
B = pathlib.Path(__file__).resolve().parents[1] / "cabinet-run-base-back"; sys.path.insert(0, str(B))
from cabinetry import *
s = importlib.util.spec_from_file_location("base_back", B / "build.py"); base = importlib.util.module_from_spec(s); s.loader.exec_module(base)
RIM, FLOOR = 0.1594, -0.004


def build():
    lip = base.sink_outline(0.018); rim = base.sink_outline(0.003); n = len(rim); bm = bmesh.new(); rings = []; add_ring = lambda pts, z: rings.append([bm.verts.new((x, y, z if not callable(z) else z(x, y))) for x, y in pts]); c = Vector((0, -0.005))
    nor = []
    for i in range(n): t = (Vector(rim[(i + 1) % n]) - Vector(rim[i - 1])).normalized(); m = Vector((t.y, -t.x)); nor.append(m if m.dot(Vector(rim[i]) - c) > 0 else -m)
    ins = lambda d: [tuple(Vector(p) - m * d) for p, m in zip(rim, nor)]
    add_ring(lip, RIM - 0.010); add_ring(lip, RIM); add_ring(rim, RIM); add_ring(ins(0.001), RIM - 0.002); add_ring(ins(0.0022), RIM - 0.006); add_ring(ins(0.008), 0.04); r = 0.028
    for a in (0, 18, 36, 54, 72, 90): k = math.radians(a); add_ring(ins(0.010 + r * (1 - math.cos(k))), FLOOR + 0.004 + r * (1 - math.sin(k)))
    # The floor is almost flat and dishes softly toward the drain in its last 7 cm. Its rings are divided evenly by angle around the drain, or the straight sides would make
    # long thin faces there. The one strip between the two divisions lies in the flat part, where nobody can see it.
    edge = [Vector((v.co.x, v.co.y)) for v in rings[-1]]; m = 96; ways = [Vector((math.cos(a), math.sin(a))) for a in (math.atan2(edge[0].y, edge[0].x) + side_ * i * math.tau / m for i in range(m))] if (side_ := 1 if sum(a.x * b.y - a.y * b.x for a, b in zip(edge, edge[1:] + edge[:1])) > 0 else -1) else []
    far = lambda w: min(t for p, q in zip(edge, edge[1:] + edge[:1]) for k in [w.x * (q - p).y - w.y * (q - p).x] if abs(k) > 1e-9 for t, s in [((p.x * (q - p).y - p.y * (q - p).x) / k, (p.x * w.y - p.y * w.x) / k)] if t > 0 and -1e-6 <= s <= 1 + 1e-6)
    L = [far(w) for w in ways]; dish = lambda d: 0.0035 * max(0.0, min(1.0, (0.130 - d) / 0.072)) ** 2; high = FLOOR + 0.004; floor = []
    for t in (0.985, 0.8, 0.6, 0.42, 0.28, 0.17, 0.09, 0.035, 0.0): D = [0.0550 + (l - 0.0550) * t for l in L]; floor.append([bm.verts.new((*(w * d), high - dish(d))) for w, d in zip(ways, D)])
    floor.append([bm.verts.new((*(w * 0.0535), FLOOR - 0.0030)) for w in ways])
    for a, b in zip(floor, floor[1:]):
        for i in range(m): bm.faces.new((a[i], a[(i + 1) % m], b[(i + 1) % m], b[i]))
    turn_ = lambda p: (side_ * (math.atan2(p.y, p.x) - math.atan2(edge[0].y, edge[0].x)) + 1e-6) % math.tau; A = [*(turn_(e) for e in edge), math.tau]; B = [i * math.tau / m for i in range(m + 1)]; i = j = 0; O, I = rings[-1], floor[0]
    while i < n or j < m:                                               # a strip of triangles between the two divisions
        if j == m or i < n and A[i + 1] <= B[j + 1]: bm.faces.new((O[i % n], O[(i + 1) % n], I[j % m])); i += 1
        else: bm.faces.new((O[i % n], I[(j + 1) % m], I[j % m])); j += 1
    for a, b in zip(rings, rings[1:]):
        for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); up = min(bm.faces, key=lambda f: abs(f.calc_center_median().z - FLOOR - 0.002)); 
    if up.normal.z < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new("bowl"); bm.to_mesh(me); bm.free(); o = add("bowl", me, "metal-chrome-brushed"); smooth(o, 50); world_uv(o)
    ring = lathe("flange", [(0.0556, FLOOR - 0.0010), (0.0556, FLOOR + 0.0012), (0.0545, FLOOR + 0.0020), (0.0490, FLOOR + 0.0019), (0.0410, FLOOR + 0.0008), (0.0372, FLOOR - 0.001), (0.0365, FLOOR - 0.006), (0.0345, FLOOR - 0.0245), (0.0, FLOOR - 0.0255)], "metal-chrome-polished", segments=72)
    cup = lathe("basket", [(0.0362, FLOOR - 0.0045), (0.0340, FLOOR - 0.0032), (0.0315, FLOOR - 0.005), (0.0300, FLOOR - 0.0115), (0.0270, FLOOR - 0.0135), (0.0110, FLOOR - 0.0128), (0.0060, FLOOR - 0.0120), (0.0052, FLOOR - 0.0060), (0.0085, FLOOR - 0.0030), (0.0085, FLOOR - 0.0005), (0.0060, FLOOR + 0.0014), (0, FLOOR + 0.0018)], "metal-chrome-polished", segments=48)
    holes = []
    for rr, k, off in ((0.0238, 16, 0), (0.0188, 12, 0.13), (0.0143, 8, 0.05)):
        for i in range(k):
            a = i * math.tau / k + off; q = [(rr * math.cos(a) + 0.0017 * math.cos(j * math.tau / 8), rr * math.sin(a) + 0.0017 * math.sin(j * math.tau / 8), FLOOR - 0.0126) for j in range(8)]; h = mesh("hole", q, [tuple(range(8))], "rubber-black")
            if h.data.polygons[0].normal.z < 0: h.data.flip_normals()
            holes.append(h)
    finish("drain", [ring, cup, *holes], "dynamic")
