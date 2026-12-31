"""Helpers for upholstery and pillows, shared by the soft furniture of this project.

The way of working: build a panel or cushion much finer than the browser could take, let Blender's cloth simulation settle it
(cloth a little larger than its filling, held short along the seams, so it puckers and creases by itself), then reduce it to a
budget and give the small mesh the surface directions of the fine one."""
import math
import bmesh, bpy, numpy as np
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform, delaunay_2d_cdt
from bl.common import add, join, material, material_spec


# ---------------------------------------------------------------- outlines

def outline(corners, step=0.012, bow=None):
    """A closed outline, counterclockwise, from [(x, y, corner radius), ...], as points about `step` apart."""
    n, pts = len(corners), []
    for i in range(n):
        a, b, c = (Vector(corners[(i + k) % n][:2]) for k in (-1, 0, 1)); r = corners[i][2]
        d1, d2 = (a - b).normalized(), (c - b).normalized(); half = d1.angle(d2) / 2; t = r / math.tan(half)
        p, q = b + d1 * t, b + d2 * t; mid = b + (d1 + d2).normalized() * (r / math.sin(half)); k = max(2, math.ceil(r * (math.pi - 2 * half) / step))
        va, vb = p - mid, q - mid; ang = math.atan2(va.x * vb.y - va.y * vb.x, va.dot(vb))
        pts += [mid + Matrix.Rotation(ang * j / k, 2) @ va for j in range(k + 1)]
    out = []
    for i, p in enumerate(pts):                            # fill the straight runs
        q = pts[(i + 1) % len(pts)]; k = max(1, round((q - p).length / step)); out += [p.lerp(q, j / k) for j in range(k)]
    return [Vector(bow(p)) if bow else p for p in out]


def edge_distance(p, ring):
    best = 1e9
    for a, b in zip(ring, ring[1:] + ring[:1]):
        d = b - a; t = max(0, min(1, (p - a).dot(d) / max(d.length_squared, 1e-12))); best = min(best, (a + d * t - p).length)
    return best


def _inside(x, y, ring):
    c = False
    for a, b in zip(ring, ring[1:] + ring[:1]):
        if (a.y > y) != (b.y > y) and x < (b.x - a.x) * (y - a.y) / (b.y - a.y) + a.x: c = not c
    return c


def fill(ring, step=0.012):
    """Even triangles inside an outline. The first len(ring) points are the outline itself. Returns points, triangles, distance to the edge."""
    xs, ys = [p.x for p in ring], [p.y for p in ring]; pts, h = list(ring), step * math.sqrt(3) / 2; dist = [0.0] * len(ring)
    for j in range(int((max(ys) - min(ys)) / h) + 2):
        for i in range(int((max(xs) - min(xs)) / step) + 2):
            x, y = min(xs) + (i + .5 * (j % 2)) * step, min(ys) + j * h
            if _inside(x, y, ring):
                p = Vector((x, y)); d = edge_distance(p, ring)
                if d > step * .6: pts.append(p); dist.append(d)
    co, _, faces, *_ = delaunay_2d_cdt(pts, [], [list(range(len(ring)))], 1, 1e-7)
    assert len(co) == len(pts); return pts, [tuple(f) for f in faces], dist


# ---------------------------------------------------------------- a boxed cushion

def cushion(name, ring, place, mat, step=0.012, band=6, uv_shift=(0, 0), bulge=0.0):
    """A cushion with a front panel, a back panel, and a band (boxing) between them.
    place(x, y, side, d) gives the real point: side 0 is the front panel, 1 the back, between them the band; d the distance to the seam.
    Returns the object and the point numbers along the front and back seams. Texture follows the flat pattern pieces."""
    pts, tris, dist = fill(ring, step); n, m = len(ring), len(pts); su, sv = material_spec(mat).get("size_m", [1, 1])
    verts = [place(p.x, p.y, 0, d) for p, d in zip(pts, dist)] + [place(p.x, p.y, 1, d) for p, d in zip(pts, dist)]
    faces = list(tris) + [tuple(m + i for i in reversed(t)) for t in tris]
    uvs = [[(pts[i].x + uv_shift[0], pts[i].y + uv_shift[1]) for i in t] for t in tris] + [[(-pts[i].x + uv_shift[0] + .31, pts[i].y + uv_shift[1]) for i in reversed(t)] for t in tris]
    run = [0]
    for a, b in zip(ring, ring[1:] + ring[:1]): run.append(run[-1] + (b - a).length)
    rows = [list(range(n))]; out = [Vector(((q - o).y, -(q - o).x)).normalized() for o, q in zip(ring[-1:] + ring[:-1], ring[1:] + ring[:1])]
    for k in range(1, band):
        b = bulge * math.sin(math.pi * k / band); rows.append(list(range(len(verts), len(verts) + n))); verts += [place(p.x + o.x * b, p.y + o.y * b, k / band, 0) for p, o in zip(ring, out)]
    rows.append(list(range(m, m + n))); height = (Vector(verts[0]) - Vector(verts[m])).length
    for k in range(band):
        for i in range(n):
            j = (i + 1) % n; faces.append((rows[k][j], rows[k][i], rows[k + 1][i], rows[k + 1][j])); a, b = -height * k / band + uv_shift[1], -height * (k + 1) / band + uv_shift[1]
            uvs.append([(run[i + 1], a), (run[i], a), (run[i], b), (run[i + 1], b)])
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces); uv = me.uv_layers.new(name="UVMap")
    for poly, q in zip(me.polygons, uvs):
        for li, (u, v) in zip(poly.loop_indices, q): uv.data[li].uv = (u / su, v / sv)
    seams = {frozenset(e) for r in (rows[0], rows[-1]) for e in zip(r, r[1:] + r[:1])}
    for e in me.edges: e.use_seam = frozenset(e.vertices) in seams
    o = add(name, me, mat); shade(o); return o, rows[0], rows[-1], [min(d, 1) for d in dist]


def shade(o): o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))


def block(name, lo, hi, r, mat, step=0.03, warp=None, skip=()):
    """An upholstered block: a box with round edges and an even grid on every face, so it can be warped. skip: faces to leave out, such as "-z"."""
    lo, hi = Vector(lo), Vector(hi)
    def ticks(a, b):                                       # where grid lines run: close together around the rounding
        k = max(1, round((b - a - 2 * r) / step)); t = [r * math.tan(math.radians(g)) for g in (45, 30, 15)]
        return [a + r - v for v in t] + [a + r + (b - a - 2 * r) * i / k for i in range(k + 1)] + [b - r + v for v in t[::-1]]
    grid = [ticks(lo[i], hi[i]) for i in range(3)]; bm = bmesh.new(); seen = {}
    def vert(p):
        q = Vector([min(max(p[i], lo[i] + r), hi[i] - r) for i in range(3)]); d = p - q
        if d.length > 1e-9: q += d.normalized() * r
        key = tuple(round(c, 5) for c in q)
        if key not in seen: seen[key] = bm.verts.new(warp(q) if warp else q)
        return seen[key]
    for ax in range(3):
        u, v = (ax + 1) % 3, (ax + 2) % 3
        for side, w in (("-", lo[ax]), ("+", hi[ax])):
            if side + "xyz"[ax] in skip: continue
            for a, b in zip(grid[u], grid[u][1:]):
                for c, d in zip(grid[v], grid[v][1:]):
                    q = []
                    for x, y in ((a, c), (b, c), (b, d), (a, d)): p = Vector(); p[ax], p[u], p[v] = w, x, y; q.append(vert(p))
                    q = list(dict.fromkeys(q))
                    if len(q) > 2:
                        try: bm.faces.new(q if side == "+" else q[::-1])
                        except ValueError: pass
    bm.normal_update(); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, mat); shade(o); return o


def skin(name, rows, uvs, mat, flip=False):
    """A sheet through rows of points, with a flat pattern position in meters for each. Points at the same place are welded."""
    su, sv = material_spec(mat).get("size_m", [1, 1]); n = len(rows[0]); F, U = [], []
    for r in range(len(rows) - 1):
        for i in range(n - 1):
            f = [(r, i), (r, i + 1), (r + 1, i + 1), (r + 1, i)]; f = f[::-1] if flip else f; F.append([a * n + b for a, b in f]); U += [uvs[a][b] for a, b in f]
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for r in rows for p in r], [], F); uv = me.uv_layers.new(name="UVMap")
    uv.data.foreach_set("uv", np.array([(u / su, v / sv) for u, v in U]).ravel()); o = add(name, me, mat); weld(o); shade(o); return o


def weld(o, dist=1e-5):
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=dist); bmesh.ops.dissolve_degenerate(bm, edges=bm.edges[:], dist=1e-6); bm.to_mesh(o.data); bm.free()


# ---------------------------------------------------------------- cloth

def collider(o, thick=0.004, friction=20):
    mod = o.modifiers.new("hit", "COLLISION"); o.collision.thickness_outer = thick; o.collision.cloth_friction = friction; o.collision.use_culling = False; return o


def settle(o, frames=50, hold=None, hold_strength=1.0, slack=None, slack_amount=0.04, pressure=0.0, gravity=1.0, tension=20, bend=0.4, mass=0.35, self_hit=0.0, fluid=0.0, volume=None, quality=8, colliders=False, damping=1.0, sew=0.0, rest=None):
    """Lets the mesh settle as cloth. hold: per point 0..1, how firmly the filling keeps it in place. slack: per point 0..1, times
    slack_amount: how much larger the cloth is than drawn (negative amounts shrink it)."""
    s = bpy.context.scene; mod = o.modifiers.new("cloth", "CLOTH"); c, h = mod.settings, mod.collision_settings
    def group(name, w):
        g = o.vertex_groups.new(name=name); vals = np.round(np.clip(np.asarray(w, float), 0, 1), 3)
        for v in np.unique(vals): g.add(np.nonzero(vals == v)[0].tolist(), float(v), "REPLACE")
        return name
    c.quality, c.mass, c.air_damping, c.time_scale = quality, mass, damping, 1
    c.tension_stiffness = c.compression_stiffness = tension; c.shear_stiffness = tension * .4; c.bending_stiffness = bend; c.bending_damping = .5
    c.tension_damping = c.compression_damping = 10; c.effector_weights.gravity = gravity
    if hold is not None: c.vertex_group_mass = group("hold", hold); c.pin_stiffness = hold_strength
    if slack is not None: c.vertex_group_shrink = group("slack", slack); c.shrink_min, c.shrink_max = 0, -slack_amount
    if pressure or fluid:
        c.use_pressure = True; c.uniform_pressure_force = pressure; c.fluid_density = fluid
        if volume: c.use_pressure_volume = True; c.target_volume = volume
    if sew: c.use_sewing_springs = True; c.sewing_force_max = sew
    if rest: c.rest_shape_key = rest
    h.use_collision = colliders; h.collision_quality = 4; h.distance_min = 0.003
    h.use_self_collision = bool(self_hit); h.self_distance_min = self_hit or 0.003
    s.frame_start, s.frame_end = 1, frames; mod.point_cache.frame_start, mod.point_cache.frame_end = 1, frames
    for f in range(1, frames + 1): s.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg).data; a = np.empty(len(ev.vertices) * 3, np.float32); ev.vertices.foreach_get("co", a)
    o.modifiers.clear(); o.vertex_groups.clear()
    if o.data.shape_keys: o.shape_key_clear()
    o.data.vertices.foreach_set("co", a); o.data.update(); s.frame_set(1); return o


def relax(o, times=1, weight=None, factor=0.5):
    """Evens out the jitter a simulation leaves behind, without shrinking the shape much."""
    me = o.data; n = len(me.vertices); co = np.empty(n * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    e = np.empty(len(me.edges) * 2, int); me.edges.foreach_get("vertices", e); e = e.reshape(-1, 2); deg = np.bincount(e.ravel(), minlength=n)[:, None]; w = 1 if weight is None else np.asarray(weight)[:, None]
    for _ in range(times):
        for f in (factor, -factor * 1.04):
            t = np.zeros_like(co); np.add.at(t, e[:, 0], co[e[:, 1]]); np.add.at(t, e[:, 1], co[e[:, 0]]); co = co + (t / deg - co) * f * w
    me.vertices.foreach_set("co", co.ravel()); me.update(); return o


def points(o): a = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", a); return a.reshape(-1, 3)
def normals(o): a = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("normal", a); return a.reshape(-1, 3)


# ---------------------------------------------------------------- piping

def welt(name, path, outward, mat, radius=0.0045, closed=True, tolerance=0.0006, longest=0.05, sides=4, lift=0.35, spread=112, ends=False):
    """Piping along a line: only the part that shows, as few points as the line allows. outward: direction away from the cushion at each point."""
    P, O = np.asarray(path, float), np.asarray(outward, float); n = len(P)
    if closed: P, O = np.vstack([P, P[:1]]), np.vstack([O, O[:1]])
    for _ in range(3):                                     # the cord is stiffer than the cloth: it runs smoother
        if closed: Q = (np.roll(P[:-1], 1, 0) + 2 * P[:-1] + np.roll(P[:-1], -1, 0)) / 4; P = np.vstack([Q, Q[:1]]); q = (np.roll(O[:-1], 1, 0) + 2 * O[:-1] + np.roll(O[:-1], -1, 0)) / 4; O = np.vstack([q, q[:1]])
        else: P[1:-1] = (P[:-2] + 2 * P[1:-1] + P[2:]) / 4; O[1:-1] = (O[:-2] + 2 * O[1:-1] + O[2:]) / 4
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); keep = [0]; i = 0
    while i < len(P) - 1:
        j = i + 1
        while j + 1 < len(P) and s[j + 1] - s[i] <= longest:
            d = P[j + 1] - P[i]; L = np.linalg.norm(d); d = d / max(L, 1e-9); w = P[i:j + 2] - P[i]
            if np.linalg.norm(w - np.outer(w @ d, d), axis=1).max() > tolerance: break
            j += 1
        keep.append(j); i = j
    T = np.gradient(P, axis=0); su, sv = material_spec(mat).get("size_m", [1, 1]); V, N, F, U = [], [], [], []; angles = [math.radians(-spread + 2 * spread * k / sides) for k in range(sides + 1)]
    for k in keep:
        t = T[k] / np.linalg.norm(T[k]); o = O[k] - t * (O[k] @ t); o /= np.linalg.norm(o); b = np.cross(t, o)
        for a in angles: d = o * math.cos(a) + b * math.sin(a); V.append(P[k] + o * radius * lift + d * radius); N.append(d)
    w = sides + 1
    for r in range(len(keep) - 1):
        for a in range(sides):
            f = (r * w + a, r * w + a + 1, (r + 1) * w + a + 1, (r + 1) * w + a); F.append(f)
            for i in f: u, v = s[keep[i // w]], angles[i % w] * radius; U.append(((u + v) * .7071 / su, (v - u) * .7071 / sv))      # cut on the bias
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], F); uv = me.uv_layers.new(name="UVMap"); uv.data.foreach_set("uv", np.array(U).ravel())
    o = add(name, me, mat); shade(o); me.normals_split_custom_set_from_vertices([tuple(x) for x in N]); return o


# ---------------------------------------------------------------- from fine to light

def reduce(o, triangles, hide=None, symmetry=False):
    """Down to about `triangles`, spending them where the shape bends, with the shading of the fine mesh. hide(center, normal) drops faces nobody can see."""
    if hide:
        bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if hide(f.calc_center_median(), f.normal)], context="FACES"); bm.to_mesh(o.data); bm.free()
    fine = o.copy(); fine.data = o.data.copy(); bpy.context.scene.collection.objects.link(fine); shade(fine)
    now = sum(len(p.vertices) - 2 for p in o.data.polygons)
    if now > triangles:
        d = o.modifiers.new("less", "DECIMATE"); d.ratio = triangles / now; d.use_collapse_triangulate = True
    t = o.modifiers.new("shade", "DATA_TRANSFER"); t.object = fine; t.use_loop_data = True; t.data_types_loops = {"CUSTOM_NORMAL"}; t.loop_mapping = "POLYINTERP_NEAREST"
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg); o.modifiers.clear(); o.data = me
    _retexture(o, fine); bpy.data.objects.remove(fine); return o


def _retexture(o, fine):
    """Looks the texture position of every corner up on the fine mesh, piece by piece, because reducing bends the weave."""
    me, uv = fine.data, fine.data.uv_layers[0].data; bm = bmesh.new(); bm.from_mesh(me); lay = bm.loops.layers.uv[0]; bm.faces.ensure_lookup_table(); piece = [-1] * len(bm.faces); count = 0
    def same(e):
        a, b = e.link_loops; f = lambda l, v: (l if l.vert == v else l.link_loop_next)[lay].uv; return all((f(a, v) - f(b, v)).length < 1e-5 for v in e.verts)
    for f in bm.faces:
        if piece[f.index] >= 0: continue
        todo = [f]; piece[f.index] = count
        while todo:
            for e in todo.pop().edges:
                if len(e.link_faces) == 2 and same(e):
                    for g in e.link_faces:
                        if piece[g.index] < 0: piece[g.index] = count; todo.append(g)
        count += 1
    co = [v.co for v in bm.verts]; tris = [[] for _ in range(count)]; coords = [[] for _ in range(count)]
    for t in bm.calc_loop_triangles(): k = piece[t[0].face.index]; tris[k].append([l.vert.index for l in t]); coords[k].append([l[lay].uv.copy() for l in t])
    trees = [BVHTree.FromPolygons(co, t) for t in tris]; whole = BVHTree.FromPolygons(co, [t for k in tris for t in k]); owner = [k for k, t in enumerate(tris) for _ in t]
    out, m = o.data.uv_layers[0].data, o.data
    for poly in m.polygons:
        k = owner[whole.find_nearest(poly.center)[2]]
        for li in poly.loop_indices:
            p, _, i, _ = trees[k].find_nearest(m.vertices[m.loops[li].vertex_index].co); a, b, c = (co[j] for j in tris[k][i]); u = coords[k][i]
            out[li].uv = barycentric_transform(p, a, b, c, *(Vector((*q, 0)) for q in u)).xy
    bm.free()


def wobble(p, size, amount, seed=0):
    """Soft irregularity: a direction-free nudge of about `amount`, changing over about `size` meters."""
    q = Vector(p) / size + Vector((seed * 7.1, seed * 3.3, seed * 1.7)); return noise.noise(q) * amount


# ---------------------------------------------------------------- pillows

def pillow(name, side, mat, triangles, lean=10, stuffing=1.3, seed=1, piping=0.0, step=0.0098, print_size=None, slack=0.042, bend=0.18, corner=0.012):
    """A square throw pillow: two panels sewn together, stuffed, standing on its lower edge and leaning back a little against a sofa.
    side: the size of the flat cover. print_size: the panels carry one picture of that size instead of a repeating cloth."""
    r = corner; h = side / 2; inward = lambda p: Vector((p.x * (1 + .020 * (1 - min(1, abs(p.y) / h) ** 2)), p.y * (1 + .020 * (1 - min(1, abs(p.x) / h) ** 2))))      # cut with a slight bow, because stuffing draws the edges in
    ring = outline([(-h, -h, r), (h, -h, r), (h, h, r), (-h, h, r)], step, inward); pts, tris, dist = fill(ring, step); n, m = len(ring), len(pts); su, sv = material_spec(mat).get("size_m", [1, 1])
    a = math.radians(lean); up, front = Vector((0, math.sin(a), math.cos(a))), Vector((0, -math.cos(a), math.sin(a)))
    def at(i, s): p = pts[i]; return Vector((p.x, 0, 0)) + up * (p.y + h + .02) + front * s * (.012 * (1 - math.exp(-dist[i] / .04)) + .02 * dist[i] * (1 + noise.noise(Vector((p.x * 6, p.y * 6, seed * 5.3 + s)))))
    back = {i: (i if i < n else m + i - n) for i in range(m)}; verts = [at(i, 1) for i in range(m)] + [at(i, -1) for i in range(n, m)]
    faces = list(tris) + [tuple(back[i] for i in reversed(t)) for t in tris]; me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces); uv = me.uv_layers.new(name="UVMap")
    tu = (lambda p, s: (s * p.x / print_size + .5, p.y / print_size + .5)) if print_size else (lambda p, s: ((s * p.x + .3 * s) / su, p.y / sv))
    for k, poly in enumerate(me.polygons):
        t = tris[k] if k < len(tris) else tuple(reversed(tris[k - len(tris)]))
        for li, i in zip(poly.loop_indices, t): uv.data[li].uv = tu(pts[i], 1 if k < len(tris) else -1)
    o = add(name, me, mat, role="dynamic"); shade(o)
    seat = bpy.data.meshes.new("seat"); seat.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)]); seat = bpy.data.objects.new("seat", seat)
    bpy.context.scene.collection.objects.link(seat); collider(seat, .003, 30)
    w = np.ones(len(verts)); w[:n] = 0; near = np.array(dist + dist[n:]); w[(near > 0) & (near < .02)] = .5
    both = pts + pts[n:]; corner = np.array([min(1, max(0, (abs(p.x) + abs(p.y)) / h - 1.45) / .25) for p in both])
    settle(o, 32, hold=corner * .16, hold_strength=6, slack=w, slack_amount=.012, pressure=stuffing, gravity=0, tension=30, bend=1.5, mass=.25, quality=6, damping=3.0); co = points(o); deep = co @ np.array(front); print("stuffed", np.ptp(co, axis=0).round(3), "thick", np.ptp(deep).round(3))
    hold = np.full(len(w), .115); hold[:n] = .30; hold = np.maximum(hold, .36 * corner)      # stuffing fills the corners
    settle(o, 36, hold=hold, hold_strength=8, slack=w, slack_amount=slack, pressure=stuffing * .12, gravity=1, tension=30, bend=bend, mass=.3, colliders=True, quality=6, self_hit=.003, damping=2.0)
    bpy.data.objects.remove(seat)
    relax(o, 2); co, nr = points(o), normals(o); parts = [o]
    if piping: parts.append(welt("w", co[:n], co[:n] - co.mean(0) - np.outer((co[:n] - co.mean(0)) @ np.array(front), np.array(front)), mat, radius=piping, sides=4, longest=.035, tolerance=.0008, spread=125, lift=-.35)); parts[1]["role"] = "dynamic"
    extra = sum(len(p.vertices) - 2 for p in parts[1].data.polygons) if piping else 0; reduce(o, triangles - extra)
    if piping: o = join(name, parts)
    co = points(o); lo, hi = co.min(0), co.max(0); mid = (lo + hi) / 2; o.data.transform(Matrix.Translation((-mid[0], -mid[1], -lo[2]))); print(name, "size", (hi - lo).round(3)); return o
