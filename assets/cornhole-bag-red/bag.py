"""A cornhole bag: two squares of duck cloth, sewn together all around with a flat seam and a row of stitches, and filled loosely, so that it is soft and a little lumpy."""
from bl.common import *
from mathutils import noise

SIZE, SEAM, THICK = 0.152, 0.0035, 0.030


def bag(mat, seed):
    n = 22; h = SIZE / 2; bm = bmesh.new(); grid = lambda i: -h + SIZE * i / n; inner = h - SEAM
    def point(i, j, up):
        x, y = grid(i), grid(j); edge = max(abs(x), abs(y)); d = max(0, inner - edge) / inner; full = min(1, d * 2.6); full = math.sqrt(max(0, 1 - (1 - full) ** 2)) if d > 0 else 0          # steep at the seam, then nearly flat
        corner = (abs(x) / h) ** 4 * (abs(y) / h) ** 4; pull = 1 - 0.035 * math.cos(math.pi / 2 * min(1, abs(x) / h)) * (abs(y) / h) ** 3; side = 1 - 0.035 * math.cos(math.pi / 2 * min(1, abs(y) / h)) * (abs(x) / h) ** 3          # filled cloth pulls the middle of each side in
        lump = noise.noise(Vector((x * 26, y * 26, seed + up * 5))) * 0.0026 + noise.noise(Vector((x * 70, y * 70, seed * 3 + up))) * 0.0008; pucker = 0.0012 * math.sin((x if abs(y) > abs(x) else y) * 520 + seed) * max(0, 1 - abs(d - 0.06) / 0.09)
        z = (THICK / 2 - 0.0016) * full * (1 - 0.25 * corner) + (lump + pucker) * min(1, full * 1.2); return Vector((x * side, y * pull, THICK / 2 + (1 if up else -1) * (0.0011 + max(0, z))))
    V = {(i, j, up): bm.verts.new(point(i, j, up)) for i in range(n + 1) for j in range(n + 1) for up in (0, 1)}
    for i in range(n):
        for j in range(n): bm.faces.new([V[i, j, 1], V[i + 1, j, 1], V[i + 1, j + 1, 1], V[i, j + 1, 1]]); bm.faces.new([V[i, j, 0], V[i, j + 1, 0], V[i + 1, j + 1, 0], V[i + 1, j, 0]])
    rim = [(i, 0) for i in range(n)] + [(n, j) for j in range(n)] + [(n - i, n) for i in range(n)] + [(0, n - j) for j in range(n)]
    for a, b in zip(rim, rim[1:] + rim[:1]): bm.faces.new([V[(*a, 0)], V[(*b, 0)], V[(*b, 1)], V[(*a, 1)]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new("bag"); bm.to_mesh(me); bm.free(); o = add("bag", me, mat, role="dynamic"); smooth(o, 70); world_uv(o); return o
