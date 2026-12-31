"""White hot water baseboard heater. section(length) makes any length; build() makes one meter."""
from bl.common import *
from lampkit import *

WHITE = "enamel-white-warm"
FRONT = [(-0.0480, 0.0260), (-0.0560, 0.0250), (-0.0600, 0.0275), (-0.0605, 0.0330), (-0.0605, 0.1380), (-0.0590, 0.1430), (-0.0545, 0.1450), (-0.0500, 0.1430)]    # (y, z) of the sheet's outside
HOOD = [(-0.0010, 0.1870), (-0.0300, 0.1870), (-0.0365, 0.1865), (-0.0425, 0.1848), (-0.0478, 0.1820), (-0.0522, 0.1783), (-0.0557, 0.1738), (-0.0583, 0.1687), (-0.0597, 0.1645), (-0.0600, 0.1630), (-0.0575, 0.1615)]


def sheet(name, line, x0, x1, thick=0.0010, mat=WHITE):
    """Folded sheet metal, pulled along x."""
    P = [Vector(p) for p in line]; n = len(P); N = []
    for i in range(n): d = (P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized(); N.append(Vector((d.y, -d.x)))
    ring = [p for p in P] + [p + m * thick for p, m in zip(P, N)][::-1]; bm = bmesh.new(); a, b = ([bm.verts.new((x, p.x, p.y)) for p in ring] for x in (x0, x1)); k = len(ring)
    for i in range(k): bm.faces.new((a[i], a[(i + 1) % k], b[(i + 1) % k], b[i]))
    for r in (a, b):
        for i in range(n - 1): bm.faces.new((r[i], r[i + 1], r[k - 2 - i], r[k - 1 - i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, mat); smooth(o, 32); world_uv(o); return o


def cap(x, side, width=0.055):
    """End cap: a thin shell over the end of the cover. side: -1 left, 1 right."""
    side_view = [(0.0, 0.0), (0.0, 0.190), (-0.0300, 0.190), (-0.0370, 0.1896), (-0.0430, 0.1882), (-0.0482, 0.1860), (-0.0528, 0.1829), (-0.0567, 0.1791), (-0.0598, 0.1746), (-0.0620, 0.1696), (-0.0632, 0.1645), (-0.0635, 0.1590), (-0.0635, 0.0040), (-0.0622, 0.0010), (-0.0595, 0.0)]
    c = Vector((-0.030, 0.095)); bm = bmesh.new(); rows = []
    for inn, d in ((0, 0.0045), (0.0006, 0.0025), (0.0020, 0.0008), (0.0045, 0), (width, 0), (width, 0.0012)):
        row = []
        for y, z in side_view:
            yy = y if y == 0 else y + d; zz = z if z == 0 else (z - d if z > 0.095 else z + d); row.append(bm.verts.new((x - side * inn, yy, zz)))
        rows.append(row)
    n = len(side_view)
    for a, b in zip(rows, rows[1:]):
        for i in range(1, n - 1): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bm.faces.new(rows[0]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); f = max(bm.faces, key=lambda q: abs(q.normal.x) * q.calc_area())
    if f.normal.x * side < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new("cap"); bm.to_mesh(me); bm.free(); o = add("cap", me, WHITE); smooth(o, 32); world_uv(o); return o


def section(length, left=True, right=True, fin_step=0.0125):
    """A heater along +x from 0 to length, wall at y=0, room at -y, floor at z=0, 0.19 tall and 0.064 deep. left, right: with that end cap.
    For a run with an inside corner, leave out the cap there. Returns one object."""
    a, b = (0.003 if left else 0), length - (0.003 if right else 0)
    parts = [sheet("front", FRONT, a, b), sheet("hood", HOOD, a, b), box("back", (a, -0.0015, 0.004), (b, 0, 0.1865), WHITE, 0), sheet("damper", [(-0.0200, 0.1770), (-0.0330, 0.1700), (-0.0470, 0.1590), (-0.0490, 0.1560)], a, b, 0.0008)]
    lo, hi = (0.075 if left else 0.01), length - (0.075 if right else 0.01); n = max(2, round((hi - lo) / fin_step)); bm = bmesh.new()
    for i in range(n + 1):                                  # aluminum fins on the pipe
        x = lo + (hi - lo) * i / n; v = [[bm.verts.new((x + e, y, z)) for y, z in ((-0.0520, 0.050), (-0.0060, 0.050), (-0.0060, 0.125), (-0.0520, 0.125))] for e in (-0.0004, 0.0004)]; bm.faces.new(v[0]); bm.faces.new(v[1][::-1])
        for k in (0, 2, 3): bm.faces.new((v[0][k], v[0][(k + 1) % 4], v[1][(k + 1) % 4], v[1][k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new("fins"); bm.to_mesh(me); bm.free(); f = add("fins", me, "metal-aluminum-satin"); world_uv(f); parts.append(f)
    parts.append(rod("pipe", [(a, -0.029, 0.088), (b, -0.029, 0.088)], 0.0110, "metal-bronze-dark", segments=8, role="shell")); parts.append(box("inside", (a, -0.0022, 0.006), (b, -0.0016, 0.1855), "plastic-black-matte", 0))
    if left: parts.append(cap(0, -1))
    if right: parts.append(cap(length, 1))
    return fuse("heater", parts)


def build():
    o = section(1.0); o.data.transform(Matrix.Translation((-0.5, 0.03175, 0)))
