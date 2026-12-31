"""A solid timber along x: sides slightly uneven, edges worn round, drying cracks cut into the faces, each face with its own grain."""
import math, random
import bmesh, bpy
from mathutils import Vector, noise
from bl.common import add, material_spec, smooth


def timber(name, size, mat, seed, uneven=0.0022, edge=0.007, cracks=9, deep=0.007):
    L, D, H = size; rnd = random.Random(seed); su, sv = material_spec(mat)["size_m"]; bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); nx = 96
    # the outline of the cross-section, walked around: every face in steps fine enough to carry a crack
    def side(a, b, n): return [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(1, n)]
    y, z, e = D / 2, H, edge; ny, nz = max(6, round(D / 0.011)), max(6, round(H / 0.011)); arc = lambda cy, cz, a0: [(cy + e * math.cos(math.radians(a0 + d)), cz + e * math.sin(math.radians(a0 + d))) for d in (0, 30, 60, 90)]
    corner = [arc(y - e, e, -90), arc(y - e, z - e, 0), arc(-y + e, z - e, 90), arc(-y + e, e, 180)]; ring = []
    for k, n in enumerate((nz, ny, nz, ny)): ring += corner[k] + side(corner[k][-1], corner[(k + 1) % 4][0], n)
    m = len(ring); run = [0.0]
    for a, b in zip(ring, ring[1:] + ring[:1]): run.append(run[-1] + math.dist(a, b))
    marks = [(rnd.uniform(-L / 2, L / 2), rnd.randrange(m), rnd.uniform(0.25, 0.9), rnd.uniform(0.45, 1) * deep, rnd.uniform(-0.6, 0.6)) for _ in range(cracks)]
    c = Vector((0, H / 2)); rows = []
    for i in range(nx + 1):
        x = -L / 2 + L * i / nx; row = []
        for k, (py, pz) in enumerate(ring):
            p = Vector((py, pz)); out = (p - c).normalized(); a, b = Vector(ring[k - 1]), Vector(ring[(k + 1) % m]); t = (b - a).normalized(); nrm = Vector((t.y, -t.x))
            d = uneven * (noise.noise(Vector((x * 1.7, py * 9, pz * 9 + seed))) + 0.45 * noise.noise(Vector((x * 7, py * 30, pz * 30 + seed)))) - uneven * 0.75
            for cx, ck, cl, cd, slant in marks:
                far = abs(x - cx) / (cl / 2)
                if far < 1 and k == (ck + round(slant * (x - cx) * 4)) % m: d -= cd * (1 - far) ** 0.5
            q = p + nrm * d; row.append(bm.verts.new((x, q.x, q.y)))
        rows.append(row)
    shift = rnd.random(), rnd.random()
    for i in range(nx):
        for k in range(m):
            j = (k + 1) % m; f = bm.faces.new((rows[i][k], rows[i][j], rows[i + 1][j], rows[i + 1][k]))
            for l, (ii, r) in zip(f.loops, ((i, run[k]), (i, run[k + 1]), (i + 1, run[k + 1]), (i + 1, run[k]))): l[uv].uv = (shift[0] + L * ii / nx / su, shift[1] + r / sv)
    for row, way in ((rows[0], -1), (rows[-1], 1)):
        f = bm.faces.new(row)
        for l in f.loops: l[uv].uv = (l.vert.co.y / su, l.vert.co.z / sv)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, mat); smooth(o, 50); return o
