"""A sheet of plywood wrapped in tan cloth, pulled tight and stapled behind. Fine puckers only at the folded corners."""
from garagekit import *
from mathutils import noise


def build():
    w, h, t, r = 0.61, 0.915, 0.020, 0.0045; walk = [(0, 0)] + [(-0, 0)] ; sec = [(0.0, 0.0), (0.0, t - r)] + [(r - r * math.cos(a), t - r + r * math.sin(a)) for a in (math.pi / 2 * i / 4 for i in range(1, 5))] + [(0.012, t), (0.05, t), (0.20, t)]          # inset, distance from the wall
    nx, nz = 16, 24; edge = lambda i: [(-w + i + (2 * w - 2 * i) * k / nx, -h + i) for k in range(nx)] + [(w - i, -h + i + (2 * h - 2 * i) * k / nz) for k in range(nz)] + [(w - i - (2 * w - 2 * i) * k / nx, h - i) for k in range(nx)] + [(-w + i, h - i - (2 * h - 2 * i) * k / nz) for k in range(nz)]
    bm = bmesh.new(); lay = bm.loops.layers.uv.new("UVMap"); rings = []
    for i, d in sec: rings.append([bm.verts.new((x, -d + (0.0006 * noise.noise(V((x * 14, z * 14, 3))) if 0.001 < i < 0.03 else 0), z)) for x, z in edge(i)])
    flat = {}; run = 0.0
    for k, (ring, (i, d)) in enumerate(zip(rings, sec)):
        if k: run += math.dist(sec[k], sec[k - 1])
        out = max(0.0, 0.05 + 0.0 - i) if i < 0.05 else 0
        for v, (x, z), (bx, bz) in zip(ring, edge(i), edge(0)):
            e = (sum(math.dist(sec[q], sec[q + 1]) for q in range(k, len(sec) - 1)) - (sec[-1][0] - i)); sx = (1 if x > 0 else -1) if abs(abs(bx) - w) < 1e-6 else 0; sz = (1 if z > 0 else -1) if abs(abs(bz) - h) < 1e-6 else 0; flat[v] = (x + sx * e, z + sz * e)
    fs = [bm.faces.new((a[i], a[(i + 1) % len(a)], b[(i + 1) % len(a)], b[i])) for a, b in zip(rings, rings[1:]) for i in range(len(a))]; fs.append(bm.faces.new(rings[-1]))
    for f in fs:
        for l in f.loops: u, v = flat[l.vert]; l[lay].uv = (u / 0.271, v / 0.271)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.normal_update()
    if fs[-1].normal.y > 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new("cloth"); bm.to_mesh(me); bm.free(); o = add("cloth", me, "fabric-canvas-tan"); smooth(o, 80)
