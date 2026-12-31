"""Modeling helpers for the family room pieces: lofted and bent parts, turned parts, even veneers, plain colored plastic from one shared palette,
toy bricks, rows of books, and small things. Everything keeps its texture coordinates in real meters."""
import importlib.util, math, random
import bmesh, bpy, numpy as np
from mathutils import Matrix, Vector, noise
from bl.common import ROOT, add, apply, apply_transform, box, cut, harden, join, lathe, material, material_spec, pillow_box, smooth, world_uv
from shapes import (bar, copy, ground, loft, rect, round_corners, rounded, slab, smooth_line, turned)


def load(path):
    """A make.py of a material, for the numbers it shares."""
    s = importlib.util.spec_from_file_location("shared_" + path.split("/")[-2].replace("-", "_"), ROOT / path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


def rod(name, points, radii, mat, segments=10, role="shell", caps=True, closed=False, angle=50, seed=1):
    """A round bar through points, without extra steps between them. closed: a ring."""
    P = [Vector(p) for p in points]; n = len(P); rings = []; x = None
    for i, p in enumerate(P):
        d = (P[(i + 1) % n if closed else min(i + 1, n - 1)] - P[i - 1 if closed or i else 0]).normalized(); x = (d.orthogonal() if x is None else x - d * x.dot(d)).normalized(); y = d.cross(x); r = radii[i] if isinstance(radii, (list, tuple)) else radii
        rings.append([p + (x * math.cos(a) + y * math.sin(a)) * r for a in (2 * math.pi * k / segments for k in range(segments))])
    return loft(name, rings, mat, caps=caps, role=role, hard=False, angle=angle, closed=closed, seed=seed)


def shell(name, P, mat, thick=0.0012, uv=None, wrap=False, role="shell", angle=50, edges=True):
    """A thin sheet with two sides and closed edges. P[row][column]; thick goes against the normal. uv in meters, or distances along the sheet."""
    P = np.array([[tuple(p) for p in r] for r in P], float); m, n = P.shape[:2]; su, sv = material_spec(mat).get("size_m", [1, 1])
    nxt = np.roll(P, -1, 1) if wrap else np.concatenate([P[:, 1:], P[:, -1:]], 1); prv = np.roll(P, 1, 1) if wrap else np.concatenate([P[:, :1], P[:, :-1]], 1)
    N = np.cross(nxt - prv, np.gradient(P, axis=0)); N /= np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-9); Q = P - N * thick
    if uv is None:
        ring = np.concatenate([P, P[:, :1]], 1) if wrap else P; c = ring.shape[1]
        U = np.concatenate([np.zeros((m, 1)), np.cumsum(np.linalg.norm(np.diff(ring, axis=1), axis=2), 1)], 1); V = np.concatenate([np.zeros((1, c)), np.cumsum(np.linalg.norm(np.diff(ring, axis=0), axis=2), 0)], 0); uv = np.dstack([U, V])
    bm = bmesh.new(); lay = bm.loops.layers.uv.new("UVMap"); a = [[bm.verts.new(p) for p in r] for r in P]; b = [[bm.verts.new(p) for p in r] for r in Q]
    def face(vs, uvs):
        f = bm.faces.new(vs)
        for l, t in zip(f.loops, uvs): l[lay].uv = (t[0] / su, t[1] / sv)
    cols = n if wrap else n - 1
    for i in range(m - 1):
        for j in range(cols): k = (j + 1) % n; t = [uv[i][j], uv[i][j + 1], uv[i + 1][j + 1], uv[i + 1][j]]; face([a[i][j], a[i][k], a[i + 1][k], a[i + 1][j]], t); face([b[i][j], b[i + 1][j], b[i + 1][k], b[i][k]], [t[0], t[3], t[2], t[1]])
    if edges:
        for i, flip in ((0, True), (m - 1, False)):
            for j in range(cols): k = (j + 1) % n; e = [a[i][j], a[i][k], b[i][k], b[i][j]]; o = np.array([0, thick]); t = [uv[i][j], uv[i][j + 1], uv[i][j + 1] + o, uv[i][j] + o]; face(e[::-1] if flip else e, t[::-1] if flip else t)
        if not wrap:
            for j, flip in ((0, False), (n - 1, True)):
                for i in range(m - 1): e = [a[i][j], a[i + 1][j], b[i + 1][j], b[i][j]]; o = np.array([thick, 0]); t = [uv[i][j], uv[i + 1][j], uv[i + 1][j] + o, uv[i][j] + o]; face(e[::-1] if flip else e, t[::-1] if flip else t)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, mat, role=role); smooth(o, angle); return o


def place(o, at=(0, 0, 0), toward=None, turn=0.0):
    """Turns a part whose axis is +Z toward a direction and moves it. turn: degrees around its own axis first."""
    M = Matrix.Rotation(math.radians(turn), 4, "Z")
    if toward is not None: M = Vector(toward).normalized().to_track_quat("Z", "Y").to_matrix().to_4x4() @ M
    o.data.transform(Matrix.Translation(at) @ M); o.data.update(); return o


def fuse(name, objs):
    """join(), after giving every part texture coordinates. Parts without any would lose them in the join."""
    objs = [o for o in objs if o]
    for o in objs:
        if not o.data.uv_layers: world_uv(o)
        o.data.uv_layers[0].name = "UVMap"
    return join(name, objs)


def grain(o, along, seed=1):
    """Runs an even veneer along one axis of a box-like part, from a different place in the texture for each seed."""
    me = o.data; uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap"); S = material_spec(me.materials[0].name).get("size_m", [1, 1]); a = "xyz".index(along); r = random.Random(seed); du, dv = r.random(), r.random()
    for p in me.polygons:
        n = max(range(3), key=lambda i: abs(p.normal[i])); others = [i for i in range(3) if i != n]; i, j = (a, [k for k in others if k != a][0]) if n != a else others
        for l in p.loop_indices: c = me.vertices[me.loops[l].vertex_index].co; uv.data[l].uv = (c[i] / S[0] + du, c[j] / S[1] * (1 if p.normal[n] > 0 else -1) + dv + 0.13 * n)
    return o


def board(name, lo, hi, mat, along="x", seed=1, bevel=0.002, **kw): return grain(box(name, lo, hi, mat, bevel=bevel, **kw), along, seed)


def screw(at, toward, r=0.004, mat="metal-black-powder"):
    return place(lathe("screw", [(0, 0.0018), (r * 0.6, 0.0016), (r * 0.95, 0.0006), (r, 0)], mat, segments=12, role="dynamic"), at, toward)


def cushion(name, outline, z0, z1, mat, edge=0.02, crown=0.012, bulge=0.003, rings=7, seed=1, wrinkle=0.0012):
    """Upholstery over a frame with any outline (counterclockwise x, y): rounded sides, a soft crown, cloth laid flat on top and pulled down at the sides."""
    P = np.array(outline, float); n = len(P); c = P.mean(0); T = np.roll(P, -1, 0) - np.roll(P, 1, 0); N = np.stack([T[:, 1], -T[:, 0]], 1); N /= np.linalg.norm(N, axis=1, keepdims=True); off = Vector((seed * 1.7, seed * 2.3, 0)); wob = lambda x, y: wrinkle * noise.noise(Vector((x * 7, y * 7, 0)) + off)
    size = np.linalg.norm(P - c, axis=1); rows = [(P - N * 0.004, np.full(n, z0)), (P, np.full(n, z0 + 0.004))]; top = z1 - crown
    for k in range(1, 4): t = k / 4; rows.append((P + N * bulge * math.sin(math.pi * t), np.full(n, z0 + 0.004 + (top - edge - z0 - 0.004) * t)))
    for k in range(5): a = math.radians(90 * k / 4); rows.append((P - N * edge * (1 - math.cos(a)), np.full(n, top - edge * (1 - math.sin(a)))))
    inner = P - N * edge
    for k in range(1, rings): t = k / rings; Q = c + (inner - c) * (1 - t); q = 1 - (1 - t) ** 2.2; rows.append((Q, top + crown * q + np.array([wob(x, y) for x, y in Q]) * q))
    bm = bmesh.new(); lay = bm.loops.layers.uv.new("UVMap"); su, sv = material_spec(mat).get("size_m", [1, 1]); V = []; U = []
    drop = 0.0; uvs = []
    for i in range(len(rows) - 1, -1, -1):
        Q, z = rows[i]
        if i < len(rows) - 1: Qi, zi = rows[i + 1]; drop = drop + np.maximum(0, np.hypot(np.linalg.norm(Q - Qi, axis=1), z - zi) - np.linalg.norm(Q - Qi, axis=1)) if i < 10 else 0.0
        uvs.insert(0, Q + N * np.reshape(drop, (-1, 1)) if np.ndim(drop) else Q)
    for Q, z in rows: V.append([bm.verts.new((x, y, h)) for (x, y), h in zip(Q, z)])
    m = bm.verts.new((c[0], c[1], z1))
    def face(vs, t):
        f = bm.faces.new(vs)
        for l, q in zip(f.loops, t): l[lay].uv = (q[0] / su, q[1] / sv)
    for a, b, ua, ub in zip(V, V[1:], uvs, uvs[1:]):
        for i in range(n): j = (i + 1) % n; face((a[i], a[j], b[j], b[i]), (ua[i], ua[j], ub[j], ub[i]))
    for i in range(n): j = (i + 1) % n; face((V[-1][i], V[-1][j], m), (uvs[-1][i], uvs[-1][j], c))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, mat); smooth(o, 80); return o


# ---------------------------------------------------------------- plain colors from one picture

PALETTE = ["black", "dark-gray", "gray", "white", "red", "dark-red", "blue", "navy", "azure", "light-blue", "yellow", "orange", "tan", "dark-tan", "brown", "rust",
           "green", "dark-green", "lime", "sand-green", "pink", "purple", "lavender", "gold", "silver", "skin", "skin-dark", "cream", "teal", "coral", "mint", "warm-gray",
           "ink", "bone", "olive", "sky", "steel", "moss", "wine", "sand"]          # same order as in materials/wood-black-brown-foil/make.py
BRICK, PAINTED, GLAZE, COVERS = "plastic-toy-brick", "paint-small-parts", "glaze-figurine", "paper-cover-plain"


def field(color, size): k = PALETTE.index(color); return ((k % 8) + 0.5) * size, (8 - k // 8 - 0.5) * size


def paint(o, color, slot=None):
    """Gives a part one color of the palette. Its coordinates stay in meters, folded into the color's field."""
    me = o.data; m = me.materials[0].name; S = material_spec(m)["size_m"][0]; f = S / 8; cu, cv = field(color, f); lim = f * 0.42; uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    for p in me.polygons:
        n = max(range(3), key=lambda i: abs(p.normal[i])); i, j = [k for k in range(3) if k != n]; c = p.center
        for l in p.loop_indices: v = me.vertices[me.loops[l].vertex_index].co; uv.data[l].uv = ((cu + max(-lim, min(lim, v[i] - c[i]))) / S, (cv + max(-lim, min(lim, v[j] - c[j]))) / S)
    return o


def pbox(lo, hi, color, bevel=0.0008, mat=PAINTED, role="dynamic"): return paint(box("p", lo, hi, mat, bevel=bevel, role=role), color)
def plathe(profile, color, mat=PAINTED, segments=20, angle=40, role="dynamic"): o = lathe("p", profile, mat, segments=segments, role=role); smooth(o, angle); return paint(o, color)
def prod(points, r, color, mat=PAINTED, segments=8, **kw): return paint(rod("p", points, r, mat, segments=segments, role="dynamic", **kw), color)
def turnabout(o, at, axis, deg): o.data.transform(Matrix.Translation(at) @ Matrix.Rotation(math.radians(deg), 4, axis) @ Matrix.Translation(-Vector(at))); o.data.update(); return o
def shift(o, d): o.data.transform(Matrix.Translation(d)); o.data.update(); return o


def ball(center, r, color=None, mat=GLAZE, seg=20, rings=12, squash=(1, 1, 1)):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=r)
    for v in bm.verts: v.co = Vector((v.co.x * squash[0], v.co.y * squash[1], v.co.z * squash[2])) + Vector(center)
    me = bpy.data.meshes.new("ball"); bm.to_mesh(me); bm.free(); o = add("ball", me, mat, role="dynamic"); smooth(o, 180); return paint(o, color) if color else o


# ---------------------------------------------------------------- toy bricks

P, B, F = 0.0080, 0.0096, 0.0032                              # stud pitch, height of a brick and of a plate


class Bricks:
    """Builds a model out of toy bricks. Fields are cut into bricks one to four studs long; every visible face has a fine eased edge, so the joints show."""
    def __init__(self): self.bm = bmesh.new(); self.uv = self.bm.loops.layers.uv.new("UVMap"); self.M = Matrix(); self.S = material_spec(BRICK)["size_m"][0]

    def face(self, pts, color, meters=None):
        f = self.bm.faces.new([self.bm.verts.new(self.M @ Vector(p)) for p in pts]); cu, cv = field(color, self.S / 8); a = Vector(pts[0]); u = (Vector(pts[1]) - a).normalized(); n = u.cross(Vector(pts[-1]) - a); w = n.cross(u).normalized() if n.length > 1e-12 else Vector((0, 0, 1)); c = sum((Vector(p) for p in pts), Vector()) / len(pts); lim = 0.033
        for l, p in zip(f.loops, pts): d = Vector(p) - c; l[self.uv].uv = ((cu + max(-lim, min(lim, d.dot(u)))) / self.S, (cv + max(-lim, min(lim, d.dot(w)))) / self.S)

    def side(self, a, b, c, d, color, e=0.00032, deep=0.00020):
        """One side of a brick, counterclockwise from outside, with eased edges. Every face has only the upper and the left one,
        which catch the light, and the brick next to it brings the other half of the joint. The edge of a thin plate
        keeps only its long upper one, which draws the lines between stacked plates."""
        a, b, c, d = map(Vector, (a, b, c, d)); u, w = (b - a).normalized(), (d - a).normalized(); n = u.cross(w)
        if (d - a).length < 0.0025:
            i = [a, b, c - w * e, d - w * e]; self.face([c - n * deep, d - n * deep, i[3], i[2]], color); self.face(i, color); return
        if (self.M.to_3x3() @ n).z > 0.5:
            i = [a + u * e, b, c - w * e, d + (u - w) * e]; o = [p - n * deep for p in (a, c, d)]
            self.face([o[1], o[2], i[3], i[2]], color); self.face([o[2], o[0], i[0], i[3]], color)
        else:
            i = [a + u * e, b, c - w * e, d + (u - w) * e]; o = [p - n * deep for p in (a, c, d)]
            self.face([o[1], o[2], i[3], i[2]], color); self.face([o[2], o[0], i[0], i[3]], color)
        self.face(i, color)

    def stud(self, x, y, z, color, seg=10):
        """The round knob on top of a brick. With 8 sides or fewer it has no eased edge."""
        r, h = 0.0024, 0.0017; ring = [(math.cos(2 * math.pi * k / seg), math.sin(2 * math.pi * k / seg)) for k in range(seg)]; e = (0.0003, 0.88) if seg > 8 else (0.0, 1.0)
        for k in range(seg):
            (a, b), (c, d) = ring[k], ring[(k + 1) % seg]; self.face([(x + a * r, y + b * r, z), (x + c * r, y + d * r, z), (x + c * r, y + d * r, z + h - e[0]), (x + a * r, y + b * r, z + h - e[0])], color)
            if e[0]: self.face([(x + a * r, y + b * r, z + h - e[0]), (x + c * r, y + d * r, z + h - e[0]), (x + c * r * e[1], y + d * r * e[1], z + h), (x + a * r * e[1], y + b * r * e[1], z + h)], color)
        self.face([(x + a * r * e[1], y + b * r * e[1], z + h) for a, b in ring], color)

    def block(self, lo, hi, color, studs=False, bottom=True):
        """A single smooth part, in meters. studs: on its top, on the grid of its own corner."""
        (x0, y0, z0), (x1, y1, z1) = lo, hi
        self.side((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1), color); self.side((x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1), color); self.side((x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1), color); self.side((x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1), color); self.side((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1), color)
        if bottom: self.face([(x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)], color)
        if studs:
            for i in range(round((x1 - x0) / P)):
                for j in range(round((y1 - y0) / P)): self.stud(x0 + (i + 0.5) * P, y0 + (j + 0.5) * P, z1, color)

    def wedge(self, lo, hi, color, down="-y"):
        """A slope: full height at the back, 1.5 mm at the side it falls to."""
        (x0, y0, z0), (x1, y1, z1) = lo, hi; l = z0 + 0.0015; keep = self.M; c = Vector(((x0 + x1) / 2, (y0 + y1) / 2, 0)); t = {"-y": 0, "+x": 90, "+y": 180, "-x": 270}[down]; self.M = keep @ Matrix.Translation(c) @ Matrix.Rotation(math.radians(t), 4, "Z"); w, d = ((x1 - x0) / 2, (y1 - y0) / 2) if t % 180 == 0 else ((y1 - y0) / 2, (x1 - x0) / 2)
        self.face([(-w, -d, z0), (w, -d, z0), (w, -d, l), (-w, -d, l)], color); self.side((w, d, z0), (-w, d, z0), (-w, d, z1), (w, d, z1), color); self.face([(-w, -d, l), (w, -d, l), (w, d, z1), (-w, d, z1)], color); self.face([(w, -d, z0), (w, d, z0), (w, d, z1), (w, -d, l)], color); self.face([(-w, d, z0), (-w, -d, z0), (-w, -d, l), (-w, d, z1)], color); self.face([(-w, d, z0), (w, d, z0), (w, -d, z0), (-w, -d, z0)], color); self.M = keep

    def round(self, a, b, r, color, seg=16, hole=None):
        """A round part from a to b: axle, wheel, barrel."""
        a, b = Vector(a), Vector(b); d = (b - a).normalized(); x = d.orthogonal().normalized(); y = d.cross(x); e = min(0.0004, r * 0.2); l = (b - a).length; prof = [(r - e, 0.0), (r, e), (r, l - e), (r - e, l)]; prof = [(r, 0.0), (r, l)] if r < 0.0035 else prof; ring = [x * math.cos(2 * math.pi * k / seg) + y * math.sin(2 * math.pi * k / seg) for k in range(seg)]
        for (r0, t0), (r1, t1) in zip(prof, prof[1:]):
            for k in range(seg): p, q = ring[k], ring[(k + 1) % seg]; self.face([a + p * r0 + d * t0, a + q * r0 + d * t0, a + q * r1 + d * t1, a + p * r1 + d * t1], color)
        self.face([a + p * prof[0][0] for p in ring[::-1]], color); self.face([b + p * prof[-1][0] for p in ring], color)

    def sculpt(self, size, fn, h=B, origin=(0, 0, 0), longest=4, studs=True, seed=1, seg=7):
        """size: studs in x and y, layers in z. fn(x, y, z) in meters from the middle of the underside returns a color or None."""
        nx, ny, nz = size; X = lambda i: (i - nx / 2) * P + origin[0]; Y = lambda j: (j - ny / 2) * P + origin[1]; Z = lambda k: k * h + origin[2]; rnd = random.Random(seed)
        G = {}
        for i in range(nx):
            for j in range(ny):
                for k in range(nz):
                    c = fn((i + 0.5 - nx / 2) * P, (j + 0.5 - ny / 2) * P, (k + 0.5) * h)
                    if c: G[i, j, k] = c
        done = set()
        for k in range(nz):
            along = k % 2; outer, inner = (range(ny), range(nx)) if not along else (range(nx), range(ny))
            for a in outer:
                left = rnd.randint(1, longest) if longest > 1 else 1
                run = []
                def flush():
                    if run: self._brick(G, run, along, X, Y, Z, k, G[run[0]], studs, seg); run.clear()
                for b in inner:
                    q = (b, a, k) if not along else (a, b, k); c = G.get(q)
                    if c is None: flush(); continue
                    if run and (G[run[0]] != c or left <= 0): flush(); left = rnd.randint(2, longest) if longest > 1 else 1
                    run.append(q); left -= 1
                flush()

    def _brick(self, G, run, along, X, Y, Z, k, c, studs, seg):
        def open_(d): return [(i + d[0], j + d[1], l + d[2]) not in G for i, j, l in run]
        def spans(f):
            out = []; s = None
            for n, v in enumerate(f + [False]):
                if v and s is None: s = n
                if not v and s is not None: out.append((s, n)); s = None
            return out
        i0, j0, _ = run[0]; z0, z1 = Z(k), Z(k + 1)
        if not along:
            y0, y1 = Y(j0), Y(j0 + 1)
            for s, e in spans(open_((0, -1, 0))): self.side((X(i0 + s), y0, z0), (X(i0 + e), y0, z0), (X(i0 + e), y0, z1), (X(i0 + s), y0, z1), c)
            for s, e in spans(open_((0, 1, 0))): self.side((X(i0 + e), y1, z0), (X(i0 + s), y1, z0), (X(i0 + s), y1, z1), (X(i0 + e), y1, z1), c)
            for s, e in spans(open_((0, 0, 1))): self.side((X(i0 + s), y0, z1), (X(i0 + e), y0, z1), (X(i0 + e), y1, z1), (X(i0 + s), y1, z1), c)
            for s, e in spans(open_((0, 0, -1))): self.face([(X(i0 + s), y1, z0), (X(i0 + e), y1, z0), (X(i0 + e), y0, z0), (X(i0 + s), y0, z0)], c)
            ends = ((run[0], -1), (run[-1], 1))
            for (i, j, l), d in ends:
                if (i + d, j, l) not in G: x = X(i + (d > 0)); self.side(*(((x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1)) if d > 0 else ((x, y1, z0), (x, y0, z0), (x, y0, z1), (x, y1, z1))), c)
        else:
            x0, x1 = X(i0), X(i0 + 1)
            for s, e in spans(open_((1, 0, 0))): self.side((x1, Y(j0 + s), z0), (x1, Y(j0 + e), z0), (x1, Y(j0 + e), z1), (x1, Y(j0 + s), z1), c)
            for s, e in spans(open_((-1, 0, 0))): self.side((x0, Y(j0 + e), z0), (x0, Y(j0 + s), z0), (x0, Y(j0 + s), z1), (x0, Y(j0 + e), z1), c)
            for s, e in spans(open_((0, 0, 1))): self.side((x0, Y(j0 + s), z1), (x1, Y(j0 + s), z1), (x1, Y(j0 + e), z1), (x0, Y(j0 + e), z1), c)
            for s, e in spans(open_((0, 0, -1))): self.face([(x0, Y(j0 + e), z0), (x1, Y(j0 + e), z0), (x1, Y(j0 + s), z0), (x0, Y(j0 + s), z0)], c)
            for (i, j, l), d in ((run[0], -1), (run[-1], 1)):
                if (i, j + d, l) not in G: y = Y(j + (d > 0)); self.side(*(((x1, y, z0), (x0, y, z0), (x0, y, z1), (x1, y, z1)) if d > 0 else ((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1))), c)
        if studs:
            for (i, j, l), v in zip(run, open_((0, 0, 1))):
                if v: self.stud(X(i) + P / 2, Y(j) + P / 2, z1, c, seg)

    def done(self, name="bricks"):
        """Centers the model over the origin, on the floor."""
        me = bpy.data.meshes.new(name); self.bm.to_mesh(me); self.bm.free(); o = add(name, me, BRICK, role="dynamic"); smooth(o, 30); return o


def egg(p, c, r):
    """Is p inside an ellipsoid around c with radii r?"""
    return sum(((a - b) / q) ** 2 for a, b, q in zip(p, c, r)) < 1


def near(p, line):
    """Is p inside a tapering tube? line: (x, y, z, radius) points."""
    v = Vector(p)
    for a, b in zip(line, line[1:]):
        A, B_ = Vector(a[:3]), Vector(b[:3]); d = B_ - A; t = max(0, min(1, (v - A).dot(d) / d.length_squared))
        if (v - A - d * t).length < a[3] + (b[3] - a[3]) * t: return True
    return False


def center(objs, floor=True):
    """Moves everything together so that its middle is at 0, 0 and its underside on the floor."""
    pts = np.array([v.co for o in objs for v in o.data.vertices]); lo, hi = pts.min(0), pts.max(0); d = (-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2] if floor else 0)
    for o in objs: shift(o, d)
    print("center: size", (hi - lo).round(4).tolist()); return objs


# ---------------------------------------------------------------- books

def book(row, i, soft=True, cover=None):
    """Stands upright, spine to the front (-Y) at y=0, its left lower edge at the origin. Returns the book and its thickness."""
    data = load("materials/book-spines-shelf/make.py"); t, h, d = (v / 1000 for v in data.BOOKS[row][i][:3]); base = data.BOOKS[row][i][3]; ax, ay = data.at(row, i); W, H = data.W, data.H; S = material_spec(COVERS)["size_m"][0]; cu, cv = field(base, S / 8)
    c, r = (0.0005, 0.0006) if soft else (0.0022, 0.0028); e = 0.0004 if soft else 0.0030; bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap")
    line = [(0, d), (0, r)] + ([(t * k / 6, r * (2 * k / 6 - 1) ** 2) for k in range(1, 6)] if not soft else [(t * 0.06, 0), (t * 0.94, 0)]) + [(t, r), (t, d)]; inner = [(t - c, d), (t - c, c + r), (c, c + r), (c, d)]; ring = line + inner; n, m = len(ring), len(line)
    lo, hi = ([bm.verts.new((x, y, z)) for x, y in ring] for z in (0, h))
    def face(vs, kind):
        f = bm.faces.new(vs); f.material_index = 0 if kind == "spine" else 1
        for l in f.loops:
            q = l.vert.co
            l[uv].uv = ((ax + q.x) / W, 1 - (ay + h - q.z) / H) if kind == "spine" else ((data.COVER[0] + min(q.y / d, 1) * data.COVER[2]) / W, 1 - (data.COVER[1] + (1 - q.z / h) * data.COVER[3]) / H) if kind == "cover" else ((cu + (q.y - d / 2) * 0.9 + q.x) / S, (cv + (q.z - h / 2) * 0.9) / S)
        return f
    for k in range(n):
        j = (k + 1) % n; kind = "spine" if 1 <= k < m - 2 else "cover" if cover and k == m - 2 else "plain"
        f = face((lo[k], lo[j], hi[j], hi[k]), kind); f.material_index = 0 if kind in ("spine", "cover") else 1
    for v in (lo[::-1], hi): face(v, "plain")
    x0, x1, y0, y1, z0, z1 = c - 0.00005, t - c + 0.00005, c + r - 0.0001, d - e, e if not soft else 0.0002, h - (e if not soft else 0.0005); V = [bm.verts.new(p) for p in ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))]
    for q in ((4, 5, 6, 7), (3, 2, 1, 0), (2, 3, 7, 6)):
        f = bm.faces.new([V[a] for a in q]); f.material_index = 2
        for l in f.loops: p = l.vert.co; l[uv].uv = ((p.y if abs(f.normal.z) else p.z) / 0.06, p.x / 0.06)
        f.normal_update()
        for l in f.loops: p = l.vert.co; l[uv].uv = ((p.y if abs(f.normal.z) > 0.5 else p.z) / 0.06, p.x / 0.06)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new("book"); bm.to_mesh(me); bm.free(); o = add("book", me, ["book-spines-shelf", COVERS, "paper-pages"], role="dynamic"); smooth(o, 40); return o, t


def book_row(row, soft=True, lean=0.0, lean_from=0, upright_seed=1, order=None):
    """A row of books. lean: degrees to the left (the tops), growing a little from book to book; each one rests on its neighbor."""
    rnd = random.Random(upright_seed); data = load("materials/book-spines-shelf/make.py"); objs, x = [], 0.0; n = len(data.BOOKS[row])
    for i in order or range(n):
        o, t = book(row, i, soft(i) if callable(soft) else soft); y = rnd.uniform(0, 0.010); a = 0.0 if i < lean_from else lean * (1 + 0.015 * (i - lean_from))
        if a: q = math.radians(a); o.data.transform(Matrix.Translation((x, y, 0)) @ Matrix.Rotation(-q, 4, "Y")); lift = -min(v.co.z for v in o.data.vertices); shift(o, (0, 0, lift)); x += t / math.cos(q) + 0.0002
        else: shift(o, (x, y, 0)); x += t + 0.0004
        objs.append(o)
    o = join("books", objs); center([o]); return o


# ---------------------------------------------------------------- honey pine

PLANKS = [0.0887, 0.1826, 0.2747, 0.3670, 0.4604, 0.5528, 0.6465, 0.7390, 0.8323, 0.9270]      # middle of each plank in wood-pine-honey, counted from the top


def pine(o, along, plank, start=0.0):
    """Runs the grain along x, y, or z and keeps the part inside one plank, so that no glue line falls on it."""
    me = o.data; uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap"); S = 1.05; a = "xyz".index(along); pts = np.array([v.co for v in me.vertices]); mid = (pts.min(0) + pts.max(0)) / 2; v0 = 1 - PLANKS[plank % len(PLANKS)]
    for p in me.polygons:
        n = max(range(3), key=lambda i: abs(p.normal[i])); rest = [i for i in range(3) if i != a]; j = [i for i in rest if i != n][0] if n != a else rest[0]; k = a if n != a else rest[1]
        for l in p.loop_indices: c = me.vertices[me.loops[l].vertex_index].co; uv.data[l].uv = (c[k] / S + start, (c[j] - mid[j]) / S + v0 + (0.006 if n == rest[1] else 0))
    return o


# ---------------------------------------------------------------- frames, figures, plants of pencils

def frame(size, rail, picture, mat=None, body="paper-cover-plain", color="black", depth=0.012, lean=3.5, leg=True, inner=None, lip=0.003):
    """A small standing frame. size: outer width and height. picture: name in PRINTS. mat: width of the white board around the picture, or None. lean: degrees
    to the back. The middle of the front's lower edge is at the origin."""
    data = load("materials/wood-black-brown-foil/make.py"); _, _, _, pw, ph, px, py = data.PRINTS[picture]; W, H = data.SHEET; w, h = size; parts = []; y = -depth / 2
    prof = [(0, depth), (0, 0.0012), (0.0008, 0.0002), (0.0020, 0), (rail - 0.0030, 0), (rail - 0.0012, 0.0004), (rail, 0.0016), (rail, lip + 0.0016)]      # how far in, how far back
    bm = bmesh.new(); loops = [[bm.verts.new((sx * (w / 2 - i), y + d, h / 2 + sz * (h / 2 - i))) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for i, d in prof]
    for a, b in zip(loops, loops[1:]):
        for k in range(4): bm.faces.new((a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]))
    bm.faces.new(loops[0][::-1]); me = bpy.data.meshes.new("frame"); bm.to_mesh(me); bm.free(); o = add("frame", me, body, role="dynamic"); harden(o, 30); (paint(o, color) if body in (PAINTED, BRICK, GLAZE, COVERS) else world_uv(o)); parts.append(o)
    iw, ih = w - 2 * rail + 0.001, h - 2 * rail + 0.001; zc = h / 2; yp = y + lip
    def sheet(x, z, a, b, yy, m, uv=None):
        me = bpy.data.meshes.new("sheet"); me.from_pydata([(x - a / 2, yy, z - b / 2), (x + a / 2, yy, z - b / 2), (x + a / 2, yy, z + b / 2), (x - a / 2, yy, z + b / 2)], [], [(0, 1, 2, 3)]); q = add("sheet", me, m, role="dynamic"); world_uv(q)
        if uv:
            for l, c in zip(q.data.uv_layers[0].data, uv): l.uv = c
        return q
    a, b = (iw, ih) if mat is None else (iw - 2 * mat, ih - 2 * mat); k = min(pw / a, ph / b); cw, ch = a * k, b * k; u0, v0 = (px + (pw - cw) / 2) / W, 1 - (py + (ph + ch) / 2) / H
    parts.append(sheet(0, zc, a, b, yp + (0.0014 if mat else 0), "print-small-landscapes", [(u0, v0), (u0 + cw / W, v0), (u0 + cw / W, v0 + ch / H), (u0, v0 + ch / H)]))
    if mat:
        bm = bmesh.new(); L = [[bm.verts.new((sx * q, yy, zc + sz * r)) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for q, r, yy in ((iw / 2, ih / 2, yp), (a / 2 + 0.0012, b / 2 + 0.0012, yp), (a / 2, b / 2, yp + 0.0014))]
        for p, q in zip(L, L[1:]):
            for k in range(4): bm.faces.new((p[k], p[(k + 1) % 4], q[(k + 1) % 4], q[k]))
        me = bpy.data.meshes.new("mat"); bm.to_mesh(me); bm.free(); m = add("mat", me, COVERS, role="dynamic"); smooth(m, 20); parts.append(paint(m, "white"))
        if inner: parts += [sheet(0, zc + s * (b / 2 + 0.0055), a + 0.0125, 0.0015, yp - 0.0001, "plastic-black-satin") for s in (-1, 1)] + [sheet(s * (a / 2 + 0.0055), zc, 0.0015, b + 0.0125, yp - 0.0001, "plastic-black-satin") for s in (-1, 1)]
    q = math.radians(lean)
    if leg:                                                    # a thin board, hinged below the top, that stands on the shelf behind the frame
        top = h * 0.62; L = top * 0.985; back = top * math.sin(q) + depth / 2; parts.append(bar("leg", [(0, depth / 2 + 0.0006, top), (0, depth / 2 + 0.0006 + top * math.tan(math.radians(17)), h * 0.012)], [min(0.05, w * 0.22), min(0.065, w * 0.3)], [0.0025, 0.0025], "cardboard-gray", across=(1, 0, 0), r=0.0006, corner=1, ease=0, role="dynamic"))
    for o in parts: o.data.transform(Matrix.Translation((0, y, 0)) @ Matrix.Rotation(-q, 4, "X") @ Matrix.Translation((0, -y, 0)))
    o = join("frame", [p for p in parts if fix_uv(p)]); lo = min(v.co.z for v in o.data.vertices); return shift(o, (0, 0, -lo))


def fix_uv(o):
    if not o.data.uv_layers: world_uv(o)
    o.data.uv_layers[0].name = "UVMap"; return True


def melt(balls, voxel=0.0011, tris=3000, mat=GLAZE, relax=3, name="figure"):
    """Balls and rods of clay pressed into one smooth figure. balls: (center, radius, color[, squash]) or (a, b, ra, rb, color) for a limb.
    Every face takes the color of the part it came from."""
    parts, src = [], []
    for q in balls:
        if len(q) == 5: a, b, ra, rb, c = q; o = tube("t", [Vector(a), Vector(a).lerp(Vector(b), 0.5), Vector(b)], [ra, (ra + rb) / 2, rb], mat, segments=14); src += [(Vector(a).lerp(Vector(b), t), ra + (rb - ra) * t, c, (1, 1, 1)) for t in np.linspace(0, 1, 7)]
        else: o = ball(q[0], q[1], None, mat, 24, 14, q[3] if len(q) > 3 else (1, 1, 1)); src.append((Vector(q[0]), q[1], q[2], q[3] if len(q) > 3 else (1, 1, 1)))
        fix_uv(o); parts.append(o)
    o = join(name, parts); m = o.modifiers.new("r", "REMESH"); m.mode = "VOXEL"; m.voxel_size = voxel; apply(o); m = o.modifiers.new("s", "SMOOTH"); m.factor = 0.5; m.iterations = relax; apply(o); n = sum(len(p.vertices) - 2 for p in o.data.polygons); m = o.modifiers.new("d", "DECIMATE"); m.ratio = min(1, tris / n); apply(o)
    me = o.data; me.materials.clear(); me.materials.append(material(mat)); uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap"); S = material_spec(mat)["size_m"][0]; lim = S / 8 * 0.42; C = np.array([s[0] for s in src]); R = np.array([[s[1] * k for k in s[3]] for s in src]); print("  colors", len(src))
    for p in me.polygons:
        c = np.array(p.center); d = (np.sqrt((((c - C) / R) ** 2).sum(1)) - 1) * R.mean(1); k = int(d.argmin()); cu, cv = field(src[k][2], S / 8); n = max(range(3), key=lambda i: abs(p.normal[i])); i, j = [q for q in range(3) if q != n]
        for l in p.loop_indices: v = me.vertices[me.loops[l].vertex_index].co; uv.data[l].uv = ((cu + max(-lim, min(lim, v[i]))) / S, (cv + max(-lim, min(lim, v[j] - 0.05))) / S)
    smooth(o, 180); o["role"] = "dynamic"; return o


def tube(name, points, radii, mat, **kw):
    from bl.common import tube as t
    return t(name, points, radii, mat, role="dynamic", **kw)


def pencil(tip, top, color, r=0.0036, wood="tan"):
    """A six-sided pencil from its point to its blunt end."""
    a, b = Vector(tip), Vector(top); d = (b - a).normalized(); x = d.orthogonal().normalized(); y = d.cross(x); L = (b - a).length; out = []
    def cone(stops, c):
        bm = bmesh.new(); R = [[bm.verts.new(a + d * t + (x * math.cos(q) + y * math.sin(q)) * rr) for q in (math.pi / 3 * k for k in range(6))] for t, rr in stops]
        for p, s in zip(R, R[1:]):
            for k in range(6): bm.faces.new((p[k], p[(k + 1) % 6], s[(k + 1) % 6], s[k]))
        bm.faces.new(R[0][::-1]); bm.faces.new(R[-1]); me = bpy.data.meshes.new("pencil"); bm.to_mesh(me); bm.free(); o = add("pencil", me, PAINTED, role="dynamic"); smooth(o, 20); out.append(paint(o, c))
    cone([(0, 0.0004), (0.0050, 0.0012)], color); cone([(0.0050, 0.0012), (0.0170, r * 0.98)], wood); cone([(0.0170, r), (L - 0.0008, r), (L, r * 0.85)], color); return out


def round_box(name, w, d, h, r, wall, mat, floor=0.003, flare=0.0, rim=0.0, corner=5, z0=0.0, role="dynamic", steps=3):
    """An open tray or cup with rounded corners: outside, a soft rim, and the inside. flare: how much wider it is on top (each side)."""
    e = min(wall / 2, 0.0016); prof = [(-0.003 - wall * 0, z0), (-0.0008, z0 + 0.0006), (0, z0 + 0.003)] + [(flare * k / steps, z0 + 0.003 + (h - 0.003 - e) * k / steps) for k in range(1, steps + 1)]
    if rim: prof += [(flare + rim - e, z0 + h - e), (flare + rim, z0 + h - e * 0.4), (flare + rim - e, z0 + h)]
    prof += [(flare - wall / 2, z0 + h), (flare - wall, z0 + h - e)] + [(flare * k / steps - wall, z0 + floor + 0.004 + (h - floor - 0.004 - e) * k / steps) for k in range(steps - 1, -1, -1)] + [(-wall - 0.002, z0 + floor + 0.0008), (-wall - 0.005, z0 + floor)]
    def ring(o, z):
        hw, hd, rr = w / 2 + o, d / 2 + o, max(r + o, 0.0008); return [(cx * (hw - rr) + rr * math.cos(math.radians(a0 + 90 * k / corner)), cy * (hd - rr) + rr * math.sin(math.radians(a0 + 90 * k / corner)), z) for cx, cy, a0 in ((1, -1, -90), (1, 1, 0), (-1, 1, 90), (-1, -1, 180)) for k in range(corner + 1)]
    bm = bmesh.new(); L = [[bm.verts.new(p) for p in ring(o, z)] for o, z in prof]; n = len(L[0])
    for a, b in zip(L, L[1:]):
        for k in range(n): bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    bm.faces.new(L[0][::-1]); bm.faces.new(L[-1]); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, mat, role=role); smooth(o, 40); world_uv(o); return o


def folded(w, d, layers, t, mat, z=0.0, seed=1, at=(0, 0)):
    """Cloth folded into a flat pack: one strip that turns at the front edge, so that the folds show there. t: height of one layer."""
    n = 14; rnd = random.Random(seed); parts = []; su, sv = material_spec(mat)["size_m"]; X = [(-0.5 + i / n) * w for i in range(n + 1)]; hs = [t * rnd.uniform(0.85, 1.15) for _ in range(layers)]; zz = z
    for k in range(layers):
        h = hs[k]; m = 7; off = rnd.uniform(-0.004, 0.004); ox = rnd.uniform(-0.0025, 0.0025); wob = lambda x, s: 0.0011 * noise.noise(Vector((x * 11, seed * 3.1 + k, s))) + 0.0016 * noise.noise(Vector((x * 4, seed * 1.7 + k, s + 5)))
        sec = [(d / 2, 0.0), (d * 0.25, 0.0), (-d * 0.1, 0), (-d / 2 + h * 0.5, 0.0)] + [(-d / 2 + h * 0.5 - h * 0.5 * math.sin(math.pi * j / m), h / 2 - h / 2 * math.cos(math.pi * j / m)) for j in range(1, m)] + [(-d / 2 + h * 0.5, h), (-d * 0.1, h), (d * 0.25, h), (d / 2, h)]
        P = [[(x + ox + at[0], y + off + wob(x, 1) * 1.4 + at[1], zz + hh * (1 + (0.10 * noise.noise(Vector((x * 7, y * 7, seed + k))) if hh > 0 else 0)) - (0.0010 if hh >= h else 0) * abs(2 * x / w) ** 4 + 0.0002) for x in X] for y, hh in sec]
        bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); s = [0]
        for (y0, z0), (y1, z1) in zip(sec, sec[1:]): s.append(s[-1] + math.hypot(y1 - y0, z1 - z0))
        V = [[bm.verts.new(p) for p in r] for r in P]
        for i in range(len(V) - 1):
            for j in range(n):
                f = bm.faces.new((V[i][j], V[i + 1][j], V[i + 1][j + 1], V[i][j + 1]))
                for l, (a, b) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))): l[uv].uv = (X[b] / su + k * 0.37, s[a] / sv + k * 0.21)
        for j in (0, n):                                       # sides: the edges of the cloth inside the fold
            r = [V[i][j] for i in range(len(V))]; f = bm.faces.new(r if j else r[::-1])
            for l in f.loops: l[uv].uv = (l.vert.co.y / su, l.vert.co.z / sv)
        f = bm.faces.new([V[0][j] for j in range(n + 1)] + [V[-1][j] for j in range(n, -1, -1)])
        for l in f.loops: l[uv].uv = (l.vert.co.x / su, l.vert.co.z / sv)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new("cloth"); bm.to_mesh(me); bm.free(); o = add("cloth", me, mat, role="dynamic"); smooth(o, 60); parts.append(o); zz += h * 0.985
    return parts, zz
