"""Parts that the bathroom and laundry fixtures share: smooth lofts for porcelain and chrome, routed doors, stone slabs with holes, cloth, towels."""
import math
import numpy as np
from mathutils import noise
from bl.common import *


# ---------------------------------------------------------------- outlines, lists of (x, y), counterclockwise

def rrect(w, d, r, corner=5, cx=0.0, cy=0.0):
    """Rounded rectangle, starts at the front right corner. Always 4 * (corner + 1) points."""
    r = max(min(r, w / 2 - 1e-5, d / 2 - 1e-5), 1e-5); out = []
    for sx, sy, a0 in ((1, -1, -90), (1, 1, 0), (-1, 1, 90), (-1, -1, 180)):
        for i in range(corner + 1): a = math.radians(a0 + 90 * i / corner); out.append((cx + sx * (w / 2 - r) + r * math.cos(a), cy + sy * (d / 2 - r) + r * math.sin(a)))
    return out


def oval(a, b, n=48, cx=0.0, cy=0.0, p=2.0, start=-90.0):
    """Ellipse with half axes a and b. p over 2 makes it squarer."""
    out = []
    for i in range(n): t = math.radians(start) + 2 * math.pi * i / n; c, s = math.cos(t), math.sin(t); out.append((cx + a * math.copysign(abs(c) ** (2 / p), c), cy + b * math.copysign(abs(s) ** (2 / p), s)))
    return out


def like(points, r, cx=0.0, cy=0.0):
    """A circle whose points match an outline one to one, by direction from the middle."""
    P = np.array(points); m = P.mean(0); n = len(P); a = np.unwrap(np.arctan2(P[:, 1] - m[1], P[:, 0] - m[0])); a = 0.35 * a + 0.65 * (a[0] + 2 * np.pi * np.arange(n) / n); return [(cx + r * math.cos(t), cy + r * math.sin(t)) for t in a]


def blend(A, B, k): return [tuple(a * (1 - k) + b * k for a, b in zip(p, q)) for p, q in zip(A, B)]


def around(rings, at, step=5.0):
    """Outlines [(points, z), ...] with more points on their long sides, so that seen from a drain at `at` there is one every few degrees. Without them the floor around a round drain falls in a star of flat wedges."""
    last = [Vector(p) - Vector(at) for p in rings[-1][0]]; n = len(last); cuts = []
    for i, a in enumerate(last):                            # places on each side of the last outline that lie at even angles, used for all outlines
        b = last[(i + 1) % n]; k = max(1, math.ceil(math.degrees(a.angle(b, 0)) / step)); d = b - a; cuts.append([0.0])
        for j in range(1, k): t = math.atan2(a.y, a.x) + a.angle_signed(b, 0) * -j / k; w = Vector((-math.sin(t), math.cos(t))); cuts[-1].append(-a.dot(w) / d.dot(w))
    return [([tuple(Vector(p[i]).lerp(Vector(p[(i + 1) % n]), t)) for i in range(n) for t in cuts[i]], z) for p, z in rings]


def drained(last, z, at, r, zr, dish):
    """The floor of a basin from its last outline at height z to a round drain of radius r at height zr: almost flat, then an even round dish that begins `dish` from the middle."""
    C = Vector(at); way = [(Vector(p) - C).normalized() for p in last]; z1 = z - (z - zr) * 0.35; ring = lambda q: [tuple(C + w * q) for w in way]; edge = ring(dish); out = [(blend(last, edge, 0.5), (z + z1) / 2), (edge, z1)]
    return out + [(ring(dish + (r - dish) * s), z1 - (z1 - zr) * s ** 1.6) for s in (0.25, 0.5, 0.75, 0.9, 1.0)]


def spline(points, n, closed=True):
    """Smooth line through points, n points at even distances."""
    P = [np.array(p, float) for p in points]; m = len(P); out = []; steps = 24
    for k in range(m if closed else m - 1):
        q = [P[(k + d) % m] if closed else P[min(max(k + d, 0), m - 1)] for d in (-1, 0, 1, 2)]
        for i in range(steps): t = i / steps; out.append(0.5 * (2 * q[1] + (q[2] - q[0]) * t + (2 * q[0] - 5 * q[1] + 4 * q[2] - q[3]) * t * t + (3 * q[1] - q[0] - 3 * q[2] + q[3]) * t ** 3))
    if closed: out.append(out[0])
    else: out.append(P[-1])
    A = np.array(out); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(A, axis=0), axis=1))]); T = np.linspace(0, s[-1], n + 1)[:-1] if closed else np.linspace(0, s[-1], n)
    return [tuple(np.interp(t, s, A[:, c]) for c in range(A.shape[1])) for t in T]


# ---------------------------------------------------------------- surfaces

def loft(name, rings, mat, first=False, last=False, wrap=True, role="shell", angle=45, flat=False, uv=True, flip=None):
    """Skin over rings of 3D points, all with the same number of points. first, last: close the ends. Texture follows the surface in meters."""
    R = np.array(rings, float); m, n = R.shape[:2]; bm = bmesh.new(); lay = bm.loops.layers.uv.new("UVMap"); V = [[bm.verts.new(p) for p in r] for r in R]
    su, sv = material_spec(mat if isinstance(mat, str) else mat[0]).get("size_m", [1, 1]); ring = np.concatenate([R, R[:, :1]], 1) if wrap else R
    U = np.concatenate([np.zeros((m, 1)), np.cumsum(np.linalg.norm(np.diff(ring, axis=1), axis=2), 1)], 1); U -= U[:, -1:] / 2; W = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(R, axis=0), axis=2).mean(1))]); faces = []
    for i in range(m - 1):
        for j in range(n if wrap else n - 1):
            k = (j + 1) % n; q = [(V[i][j], U[i][j], W[i]), (V[i][k], U[i][j + 1], W[i]), (V[i + 1][k], U[i + 1][j + 1], W[i + 1]), (V[i + 1][j], U[i + 1][j], W[i + 1])]; f = bm.faces.new([a[0] for a in q])
            for l, a in zip(f.loops, q): l[lay].uv = (a[1] / su, a[2] / sv)
    for on, r in ((first, V[0][::-1]), (last, V[-1])):
        if on:
            f = bm.faces.new(r); c = f.calc_center_median(); f.normal_update(); nn = f.normal; ax = max(range(3), key=lambda i: abs(nn[i])); a, b = [i for i in range(3) if i != ax]
            for l in f.loops: l[lay].uv = ((l.vert.co[a]) / su, (l.vert.co[b]) / sv)
    if first and last and wrap: bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if flip: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    bmesh.ops.dissolve_degenerate(bm, dist=1e-7, edges=bm.edges[:]); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, mat, role=role); harden(o, angle) if flat else smooth(o, angle); return o


def lay(points, z): return [(x, y, z) for x, y in points]


def stack(name, sections, mat, **kw):
    """Solid made of flat outlines on top of each other: [(outline, z), ...]."""
    return loft(name, [lay(p, z) for p, z in sections], mat, **{"first": True, "last": True, **kw})


def inset(points, d):
    """Moves a closed outline inward by d along its own normals (counterclockwise)."""
    P = np.array(points, float); t = np.roll(P, -1, 0) - np.roll(P, 1, 0); t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9); e1 = P - np.roll(P, 1, 0); e2 = np.roll(P, -1, 0) - P
    e1 /= np.maximum(np.linalg.norm(e1, axis=1, keepdims=True), 1e-9); e2 /= np.maximum(np.linalg.norm(e2, axis=1, keepdims=True), 1e-9); c = np.sqrt(np.clip((1 + (e1 * e2).sum(1)) / 2, 0.3, 1))[:, None]; return [tuple(p) for p in P + np.column_stack([-t[:, 1], t[:, 0]]) * d / c]


def slab(name, outer, holes, z0, z1, mat, ease=0.0025, bottom=True, role="shell"):
    """A stone counter: outline and holes with softly rounded edges. A single hole must have as many points as the outline."""
    e = ease; arc = [(e * (1 - math.sin(a)), e * (1 - math.cos(a))) for a in (0, 0.55, 1.05, math.pi / 2)]                       # inset, drop, from the top edge over
    side = [(outer, i, z1 - d) for i, d in [(arc[0][0], arc[0][1])] + arc[1:]] + [(outer, i, z0 + d) for i, d in arc[::-1]]
    R = [lay(inset(p, i), z) for p, i, z in side]
    if holes: h = holes[0]; R = [lay(inset(h, -i), z) for i, z in [(i, z0 + d) for i, d in arc] + [(i, z1 - d) for i, d in arc[::-1]]] + R; o = loft(name, R, mat, flat=True, angle=50)
    else: o = loft(name, R, mat, first=True, last=True, flat=True, angle=50)
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]) if not holes else None; bm.to_mesh(o.data); bm.free()
    if holes: outward(o, (0, 0, (z0 + z1) / 2 + 1), up=True)
    harden(o, 50); world_uv(o); o["role"] = role; return o


def outward(o, probe=None, up=False):
    """Turns all faces around if the largest upward-looking area points down."""
    s = sum(p.normal.z * p.area for p in o.data.polygons if p.center.z > max(v.co.z for v in o.data.vertices) - 1e-4)
    if s < 0: o.data.flip_normals()


def panel(name, w, h, rings, mat, at=(0, 0, 0), corner=5, role="shell", angle=35, uv=None):
    """A door or drawer front that looks to -Y. rings from the back edge to the middle: (inset, how far it stands out, corner radius)."""
    o = loft(name, [[(at[0] + x, at[1] - out, at[2] + z) for x, z in rrect(w - 2 * i, h - 2 * i, r, corner)] for i, out, r in rings], mat, last=True, flat=False, role=role)
    s = sum(p.normal.y * p.area for p in o.data.polygons)
    if s > 0: o.data.flip_normals()
    harden(o, angle); world_uv(o); return o


def sweep(name, path, sections, mat, side=(1, 0, 0), caps=(True, True), role="dynamic", angle=50):
    """Carries outlines along a line. path: 3D points. sections: one outline per point, as (across, up) pairs; `side` is the starting direction of across."""
    P = [Vector(p) for p in path]; x = Vector(side); rings = []
    for i, p in enumerate(P):
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized(); x = (x - t * x.dot(t)).normalized(); y = t.cross(x); rings.append([tuple(p + x * a + y * b) for a, b in sections[i]])
    o = loft(name, rings, mat, first=caps[0], last=caps[1], role=role, angle=angle)
    if not all(caps):
        bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(o.data); bm.free(); smooth(o, angle)
    return o


def rod(name, points, radii, mat, segments=10, role="dynamic", caps=True, angle=50):
    """A round bar through points. radii: one number or one per point."""
    n = len(points); return sweep(name, points, [oval(*(2 * [radii[i] if isinstance(radii, (list, tuple)) else radii]), segments) for i in range(n)], mat, side=(0.31, 0.59, 0.74), caps=(caps, caps), role=role, angle=angle)


def turned(name, profile, mat, segments=32, role="dynamic", angle=40, at=(0, 0, 0), toward=None):
    """Turned on a lathe around Z, texture runs around it. Then its axis is turned toward a direction and it is moved."""
    P = [(max(r, 0.0), z) for r, z in profile]; R = max(r for r, _ in P); rings = [lay(oval(max(r, 1e-6), max(r, 1e-6), segments), z) for r, z in P]; o = loft(name, rings, mat, role=role, angle=angle)
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(o.data); bm.free(); smooth(o, angle); return place(o, at, toward)


def place(o, at=(0, 0, 0), toward=None, turn=0):
    if toward is not None: o.rotation_euler = Vector(toward).normalized().to_track_quat("Z", "Y").to_euler()
    elif turn: o.rotation_euler = (0, 0, math.radians(turn))
    o.location = at; bpy.context.view_layer.update(); return apply_transform(o)


def fuse(name, objs, role=None):
    """join(), after giving every part texture coordinates."""
    for o in objs:
        if not o.data.uv_layers: world_uv(o)
    for o in objs: o.data.uv_layers[0].name = "UVMap"
    o = join(name, objs)
    if role: o["role"] = role
    return o


def pivot(o, at):
    """Puts the object's own origin on its hinge, without moving it."""
    at = Vector(at); o.data.transform(Matrix.Translation(-at)); o.location = at; return o


def grain(o, along, seed):
    """Wood runs along one direction and is cut from another place of the texture for every board."""
    s = material_spec(o.data.materials[0].name).get("size_m", [1, 1]); uv = o.data.uv_layers.get("UVMap") or o.data.uv_layers.new(name="UVMap"); k = {"x": 0, "y": 1, "z": 2}[along]; du, dv = (seed * 0.377) % 1, (seed * 0.619) % 1
    for p in o.data.polygons:
        n = p.normal; ax = max(range(3), key=lambda i: abs(n[i])); rest = [i for i in range(3) if i != ax]; a = k if k in rest else rest[0]; b = [i for i in rest if i != a][0]
        for li in p.loop_indices: c = o.data.vertices[o.data.loops[li].vertex_index].co; uv.data[li].uv = (c[a] / s[0] + du, c[b] / s[1] + dv + (0.31 if ax == 2 else 0))
    return o


def sheet(name, P, mat, thick=0.0012, uv=None, wrap=False, role="shell", angle=60, pick=None):
    """Cloth: a grid of points P[row][column], rows upward, with two sides and closed edges. pick(row, column) gives a material index."""
    P = np.array(P, float); m, n = P.shape[:2]; su, sv = material_spec(mat if isinstance(mat, str) else mat[0]).get("size_m", [1, 1]); nxt = np.roll(P, -1, 1) if wrap else np.concatenate([P[:, 1:], P[:, -1:]], 1); prv = np.roll(P, 1, 1) if wrap else np.concatenate([P[:, :1], P[:, :-1]], 1)
    N = np.cross(nxt - prv, np.gradient(P, axis=0)); N /= np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-9); Q = P - N * thick; cols = n + (1 if wrap else 0)
    if uv is None:
        ring = np.concatenate([P, P[:, :1]], 1) if wrap else P; U = np.concatenate([np.zeros((m, 1)), np.cumsum(np.linalg.norm(np.diff(ring, axis=1), axis=2), 1)], 1); U -= U[:, -1:] / 2; V = np.concatenate([np.zeros((1, cols)), np.cumsum(np.linalg.norm(np.diff(ring, axis=0), axis=2), 0)], 0); uv = np.dstack([U, V])
    bm = bmesh.new(); L = bm.loops.layers.uv.new("UVMap"); a = [[bm.verts.new(p) for p in r] for r in P]; b = [[bm.verts.new(p) for p in r] for r in Q]
    def face(vs, uvs, mi=0):
        f = bm.faces.new(vs); f.material_index = mi
        for l, t in zip(f.loops, uvs): l[L].uv = (t[0] / su, t[1] / sv)
    for i in range(m - 1):
        for j in range(cols - 1):
            k = (j + 1) % n; t = [uv[i][j], uv[i][j + 1], uv[i + 1][j + 1], uv[i + 1][j]]; mi = pick(i, j) if pick else 0; face([a[i][j], a[i][k], a[i + 1][k], a[i + 1][j]], t, mi); face([b[i][j], b[i + 1][j], b[i + 1][k], b[i][k]], [t[0], t[3], t[2], t[1]], mi)
    for i, fl in ((0, True), (m - 1, False)):
        for j in range(cols - 1): k = (j + 1) % n; e = [a[i][j], a[i][k], b[i][k], b[i][j]]; o = np.array([0, thick]); t = [uv[i][j], uv[i][j + 1], uv[i][j + 1] + o, uv[i][j] + o]; face(e[::-1] if fl else e, t[::-1] if fl else t, pick(min(i, m - 2), j) if pick else 0)
    if not wrap:
        for j, fl in ((0, False), (n - 1, True)):
            for i in range(m - 1): e = [a[i][j], a[i + 1][j], b[i + 1][j], b[i][j]]; o = np.array([thick, 0]); t = [uv[i][j], uv[i + 1][j], uv[i + 1][j] + o, uv[i][j] + o]; face(e[::-1] if fl else e, t[::-1] if fl else t, pick(i, min(j, n - 2)) if pick else 0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, mat, role=role); smooth(o, angle); return o


def knob(at, mat="metal-nickel", size=1.0, toward=(0, -1, 0)):
    """Small round cabinet knob on a turned foot, as on the hall bath vanity."""
    s = size / 1000; return turned("knob", [(r * s, z * s) for r, z in ((8.6, -0.5), (8.6, 1.0), (7.6, 1.9), (6.2, 2.4), (5.0, 4.2), (4.6, 8.0), (5.6, 11.5), (9.2, 14.2), (13.6, 15.4), (15.4, 17.0), (15.8, 18.8), (15.0, 20.6), (12.6, 21.8), (10.6, 22.1), (10.2, 21.7), (9.6, 21.8), (6.0, 23.3), (0, 24.0))], mat, segments=24, at=at, toward=toward)


# ---------------------------------------------------------------- towels

def towel(name, width, front, back, bar, mat, seed=1, thick=0.0045, r=0.0085, cols=30, layers=2, role="shell", sag=1.0):
    """A towel folded lengthwise and hung over a bar at `bar` = (x, y, z), the bar along x. front, back: how far it hangs down on both sides (front is -y)."""
    X, Y, Z = bar; ph = np.random.default_rng(seed).uniform(0, 6.28, 16); w = width / 2; out = []
    for q in range(layers):                                  # q = 0 is the outer layer
        R = r + thick * (layers - q); short = q * 0.006; line = [(-R, s, -1) for s in [-front + short] + list(np.linspace(-front + short + 0.028, 0, 21))] + [(-R * math.cos(s / R), R * math.sin(s / R), 0) for s in np.linspace(0, math.pi * R, 8)[1:-1]] + [(R, -s, 1) for s in list(np.linspace(0, back - short - 0.028, 13)) + [back - short]]; rows = []
        for y, z, side in line:
            d = max(0.0, -z); k = min(1.0, d / 0.10) * sag; row = []
            for j in range(cols + 1):
                u = -1 + 2 * j / cols; x = u * w * (1 - 0.010 * q); soft = (0.0045 * math.sin(x * 17 + ph[0] + d * 3) + 0.0030 * math.sin(x * 31 + ph[1] - d * 5) + 0.006 * noise.noise(Vector((x * 9, d * 6, ph[2])))) * k
                spread = 1 - 0.020 * k * math.sin(min(d / max(front, 1e-3), 1) * math.pi) + 0.014 * noise.noise(Vector((u * 2, d * 9, ph[3] + side))) * k; dy = side * (soft + 0.006 * k) if side < 0 else side * max(soft * 0.3, -0.001)
                dz = (0.0022 * noise.noise(Vector((x * 11, ph[4], 0))) if side == 0 else 0) + (0.006 * math.sin(x * 9 + ph[5]) + 0.004 * noise.noise(Vector((x * 14, side, ph[6])))) * (d / max(front, back)) ** 2; row.append((X + x * spread, Y + y + dy, Z + z + dz))
            rows.append(row)
        two = not isinstance(mat, str); o = sheet(name, rows, mat, thick=thick * 0.94, role=role, angle=80, pick=(lambda i, j, n=len(rows): 1 if i == 0 or i == n - 2 else 0) if two else None); out.append(o)
        if two:
            a, b = (material_spec(m).get("size_m", [1, 1]) for m in mat); lay_ = o.data.uv_layers[0].data
            for p in o.data.polygons:
                if p.material_index:
                    for li in p.loop_indices: u = lay_[li].uv; lay_[li].uv = (u.x * a[0] / b[0], u.y * a[1] / b[1])
    return out


def poly(points, radii, seg=4):
    """Corners with rounded tips. Always len(points) * (seg + 1) points. Counterclockwise."""
    out = []; n = len(points); radii = radii if isinstance(radii, (list, tuple)) else [radii] * n
    for i, p in enumerate(points):
        p = Vector(p); a, b = (Vector(points[i - 1]) - p), (Vector(points[(i + 1) % n]) - p); la, lb = a.length, b.length; a /= la; b /= lb; half = a.angle(b) / 2; r = radii[i]; t = min(r / math.tan(half), la * 0.49, lb * 0.49) if half < 1.56 else r * 0.3
        for k in range(seg + 1): u = k / seg; q = p + a * t * (1 - u) ** 2 + b * t * u ** 2; out.append((q.x, q.y))          # a soft corner, tight in the middle
    return out


def shift(x=0.0, y=0.0, z=0.0):
    """Moves the finished asset, so that its origin is where the layout file measures: the middle of its place, at its underside."""
    for o in bpy.context.scene.objects: o.location += Vector((x, y, z))
