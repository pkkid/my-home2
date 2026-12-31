"""An open spiral-bound music book: two stacks of pages that curve a little, a gray cover behind them, and a black wire coil.
Built upright and flat, then leaned back by the angle of the piano's music shelf."""
import math
import bmesh, bpy
from mathutils import Matrix, Vector
from bl.common import *
W, H, LEAN = 0.2265, 0.300, math.radians(11.5)


def stack(s, thick, nx=14, nz=3):
    """Pages on one side. s is -1 for the left page, 1 for the right one."""
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); gap = .0032
    def front(i, k):                                       # the open page: dips at the coil, lifts at the free corner
        t, z = i / nx, k / nz; x = gap + (W - gap) * t
        y = thick * (1 - .42 * math.exp(-t * 9)) + .0035 * math.sin(math.pi * min(1, t * 1.25)) * (.8 + .2 * z) + .0045 * t ** 5 * (z ** 2 if s > 0 else .5 * z + .3 * (1 - z))
        return Vector((s * x, -y, z * H))
    f = [[bm.verts.new(front(i, k)) for k in range(nz + 1)] for i in range(nx + 1)]
    r = [[bm.verts.new((v.co.x - s * (.0010 * i / nx), -.0022, v.co.z)) for v in col] for i, col in enumerate(f)]
    blank = Vector((.5 + s * .47, .025))
    def face(vs, page=False):
        q = bm.faces.new(vs)
        for l in q.loops: l[uv].uv = (.5 + l.vert.co.x / (2 * W) * .998, l.vert.co.z / H) if page else blank + Vector((l.vert.co.z * .05, l.vert.co.y))
    for i in range(nx):
        for k in range(nz): face((f[i][k], f[i + 1][k], f[i + 1][k + 1], f[i][k + 1]), True)
        face((r[i][0], r[i + 1][0], f[i + 1][0], f[i][0])); face((f[i][nz], f[i + 1][nz], r[i + 1][nz], r[i][nz]))
    for k in range(nz): face((f[nx][k], r[nx][k], r[nx][k + 1], f[nx][k + 1])); face((r[0][k], f[0][k], f[0][k + 1], r[0][k + 1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if (bm.faces[:][0].normal.y > 0): bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new("pages"); bm.to_mesh(me); bm.free(); o = add("pages", me, "paper-sheet-music", role="dynamic"); smooth(o, 40); return o


def build():
    parts = [stack(-1, .0085), stack(1, .0110)]
    for s in (-1, 1):
        c = box("cover", (min(s * .0032, s * .2325), -.0020, -.0012), (max(s * .0032, s * .2325), 0, H + .0015), "paper-cover-gray", .0004, role="dynamic"); world_uv(c); parts.append(c)
    n = 31; bm = bmesh.new()
    for i in range(n):                                     # wire loops through both page edges
        z = .010 + (H - .020) * i / (n - 1); rings = []
        for k in range(6):
            a = math.radians(-35 + 250 * k / 5); c = Vector((.0074 * math.cos(a), -.0062 - .0066 * math.sin(a), z + .0012 * (k / 5 - .5))); out = Vector((math.cos(a), -math.sin(a), 0))
            rings.append([bm.verts.new(c + .0008 * (out * math.cos(b) + Vector((0, 0, 1)) * math.sin(b))) for b in (0, 2.094, 4.189)])
        for a, b in zip(rings, rings[1:]):
            for k in range(3): bm.faces.new((a[k], a[k - 1], b[k - 1], b[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new("coil"); bm.to_mesh(me); bm.free(); coil = add("coil", me, "plastic-black-satin", role="dynamic"); smooth(coil, 180); world_uv(coil); parts.append(coil)
    o = join("sheet-music", parts)
    o.data.transform(Matrix.Rotation(-LEAN, 4, "X")); lo = min(v.co.z for v in o.data.vertices); ys = [v.co.y for v in o.data.vertices]
    o.data.transform(Matrix.Translation((0, -(min(ys) + max(ys)) / 2, -lo))); print("back lower edge at", (0, -(min(ys) + max(ys)) / 2, -lo))
